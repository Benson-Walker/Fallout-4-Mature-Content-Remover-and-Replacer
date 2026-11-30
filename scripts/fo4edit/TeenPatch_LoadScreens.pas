{
  Teen Patch - remove the 3D models from loading screens (DRAFT, test on the PC).

  Reads "teen-patch-loadscreens.txt": either the word  all  (every loading screen in the
  load order) or one loading screen per line as form:<plugin>:<6-digit id>.
  For each, it copies the winning version into TeenPatch.esp and removes its 3D model
  (NNAM - Loading Screen NIF). The tips and the background stay; their text is covered
  by the scanner like every other text. Writes ONLY to TeenPatch.esp.
  Messages show counts only.
}
unit userscript;

const
  PATCH_NAME = 'TeenPatch.esp';
  LIST_NAME  = 'teen-patch-loadscreens.txt';

var
  forms: TStringList;
  doAll: Boolean;
  patch: IInterface;
  nCleared, nNoModel: Integer;

function FindLoadedFile(name: string): IInterface;
var
  i: Integer;
begin
  Result := nil;
  for i := 0 to FileCount - 1 do
    if LowerCase(GetFileName(FileByIndex(i))) = LowerCase(name) then begin
      Result := FileByIndex(i);
      Exit;
    end;
end;

procedure Handle(r: IInterface);
var
  w, o, m: IInterface;
begin
  w := WinningOverride(r);
  if not Assigned(ElementBySignature(w, 'NNAM')) then begin
    nNoModel := nNoModel + 1;
    Exit;
  end;
  if GetFileName(GetFile(w)) = GetFileName(patch) then
    o := w
  else begin
    AddRequiredElementMasters(w, patch, False);
    o := wbCopyElementToFile(w, patch, False, True);
  end;
  m := ElementBySignature(o, 'NNAM');
  if Assigned(m) then begin
    Remove(m);
    nCleared := nCleared + 1;
  end;
end;

function Initialize: Integer;
var
  i, j: Integer;
  raw: TStringList;
  line, key: string;
  f, g, r: IInterface;
begin
  Result := 0;
  forms := TStringList.Create;
  doAll := False;
  nCleared := 0; nNoModel := 0;
  if not FileExists(ScriptsPath + LIST_NAME) then begin
    AddMessage('ERROR: ' + ScriptsPath + LIST_NAME + ' not found.');
    Exit;
  end;
  raw := TStringList.Create;
  raw.LoadFromFile(ScriptsPath + LIST_NAME);
  for i := 0 to raw.Count - 1 do begin
    line := LowerCase(Trim(raw[i]));
    if line = 'all' then doAll := True
    else if Copy(line, 1, 5) = 'form:' then forms.Add(line);
  end;
  raw.Free;
  if not doAll and (forms.Count = 0) then begin
    AddMessage('The list is empty: write  all  or loading-screen ids.');
    Exit;
  end;
  patch := FindLoadedFile(PATCH_NAME);
  if not Assigned(patch) then begin
    if FileExists(DataPath + PATCH_NAME) then begin
      AddMessage('ERROR: ' + PATCH_NAME + ' exists but is not loaded. Load it and run again.');
      Exit;
    end;
    patch := AddNewFileName(PATCH_NAME, True);
  end;
  for i := 0 to FileCount - 1 do begin
    f := FileByIndex(i);
    if GetFileName(f) <> PATCH_NAME then begin
      g := GroupBySignature(f, 'LSCR');
      if Assigned(g) then
        for j := 0 to ElementCount(g) - 1 do begin
          r := ElementByIndex(g, j);
          if IsMaster(r) then begin
            key := LowerCase('form:' + GetFileName(f) + ':' + IntToHex(FormID(r) and $00FFFFFF, 6));
            if doAll or (forms.IndexOf(key) >= 0) then Handle(r);
          end;
        end;
    end;
  end;
  AddMessage('Loading-screen models removed: ' + IntToStr(nCleared) + '. Already without a model: ' +
             IntToStr(nNoModel) + '.');
  AddMessage('Nothing is saved until you close FO4Edit and tick ' + PATCH_NAME + '.');
  forms.Free;
end;

end.
