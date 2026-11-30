{
  Teen Patch - switch off placed gore that isn't inside a merged mesh (DRAFT, test on the PC).

  Reads "teen-patch-gore.txt": one gore BASE object per line as form:<plugin>:<6-digit id>
  (picked from the survey's TeenSurvey_gore_objects.csv after the image review).

  Gore CONTAINERS that hold loot are never switched off (the loot would go with them).
  Give them a harmless look instead:
      form:<plugin>:<id> => Meshes\<a neutral container model from the game>.nif
  The container keeps its place, its contents and how it opens; only its model changes,
  on the base record, so every copy changes at once.
  For every placed copy of each:
    inside a precombined (merged) mesh   left alone: the material blanking
                                         (scripts/gore/gore_blank.py) handles those
    something else points at it          left alone, listed for a manual look (a quest,
                                         a script, or objects that switch on/off with it)
    already switched off                 counted
    otherwise                            switched off (Initially Disabled) in TeenPatch.esp
  Writes ONLY to TeenPatch.esp. Nothing is deleted: turning the patch off brings it back.
  Messages show ids and counts only.
}
unit userscript;

const
  PATCH_NAME = 'TeenPatch.esp';
  LIST_NAME  = 'teen-patch-gore.txt';

var
  forms, models, scannedCells, precombined: TStringList;
  patch: IInterface;
  nOff, nAlready, nPre, nManual, nSwapped: Integer;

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

procedure CollectRefLinks(e: IInterface);
var
  i: Integer;
  c, l: IInterface;
begin
  for i := 0 to ElementCount(e) - 1 do begin
    c := ElementByIndex(e, i);
    l := LinksTo(c);
    if Assigned(l) then
      if Signature(l) = 'REFR' then
        if precombined.IndexOf(IntToHex(FormID(l), 8)) < 0 then
          precombined.Add(IntToHex(FormID(l), 8));
    CollectRefLinks(c);
  end;
end;

function InPrecombine(ref: IInterface): Boolean;
var
  cell, x: IInterface;
  key: string;
begin
  Result := False;
  cell := LinksTo(ElementByName(ref, 'Cell'));
  if not Assigned(cell) then Exit;
  cell := WinningOverride(cell);
  key := IntToHex(FormID(cell), 8);
  if scannedCells.IndexOf(key) < 0 then begin
    scannedCells.Add(key);
    x := ElementBySignature(cell, 'XCRI');
    if Assigned(x) then CollectRefLinks(x);
  end;
  Result := precombined.IndexOf(IntToHex(FormID(ref), 8)) >= 0;
end;

{ True if any record other than a cell points at this placed object. }
function SomethingPointsAt(ref: IInterface): Boolean;
var
  i: Integer;
  s: string;
begin
  Result := False;
  for i := 0 to ReferencedByCount(ref) - 1 do begin
    s := Signature(ReferencedByIndex(ref, i));
    if (s <> 'CELL') and (s <> 'WRLD') then begin
      Result := True;
      Exit;
    end;
  end;
end;

procedure HandleBase(obj: IInterface);
var
  i: Integer;
  ref, w, o: IInterface;
begin
  for i := 0 to ReferencedByCount(obj) - 1 do begin
    ref := ReferencedByIndex(obj, i);
    if (Signature(ref) = 'REFR') and IsMaster(ref) then
      if FormID(LinksTo(ElementBySignature(ref, 'NAME'))) = FormID(obj) then begin
        w := WinningOverride(ref);
        if GetIsInitiallyDisabled(w) then
          nAlready := nAlready + 1
        else if InPrecombine(ref) then
          nPre := nPre + 1
        else if SomethingPointsAt(ref) then begin
          nManual := nManual + 1;
          AddMessage('Manual look (something points at it): ' + GetFileName(GetFile(ref)) + ':' +
                     IntToHex(FormID(ref) and $00FFFFFF, 6));
        end else begin
          if GetFileName(GetFile(w)) = GetFileName(patch) then
            o := w
          else begin
            AddRequiredElementMasters(w, patch, False);
            o := wbCopyElementToFile(w, patch, False, True);
          end;
          SetIsInitiallyDisabled(o, True);
          nOff := nOff + 1;
        end;
      end;
  end;
end;

{ A container gets a new model instead of being switched off. }
procedure SwapModel(obj: IInterface; model: string);
var
  w, o: IInterface;
begin
  w := WinningOverride(obj);
  if GetFileName(GetFile(w)) = GetFileName(patch) then
    o := w
  else begin
    AddRequiredElementMasters(w, patch, False);
    o := wbCopyElementToFile(w, patch, False, True);
  end;
  SetElementEditValues(o, 'Model\MODL', model);
  nSwapped := nSwapped + 1;
end;

procedure ScanSig(f: IInterface; sig: string);
var
  j, k: Integer;
  g, r: IInterface;
  key: string;
begin
  g := GroupBySignature(f, sig);
  if not Assigned(g) then Exit;
  for j := 0 to ElementCount(g) - 1 do begin
    r := ElementByIndex(g, j);
    if IsMaster(r) then begin
      key := LowerCase('form:' + GetFileName(f) + ':' + IntToHex(FormID(r) and $00FFFFFF, 6));
      k := forms.IndexOf(key);
      if k >= 0 then begin
        if models[k] <> '' then
          SwapModel(r, models[k])
        else if sig = 'CONT' then begin
          nManual := nManual + 1;
          AddMessage('Container left alone (it may hold loot): give it a model with  => Meshes\...nif : ' + key);
        end else
          HandleBase(r);
      end;
    end;
  end;
end;

function Initialize: Integer;
var
  i: Integer;
  f: IInterface;
  raw: TStringList;
  line: string;
begin
  Result := 0;
  forms := TStringList.Create;
  models := TStringList.Create;
  scannedCells := TStringList.Create; scannedCells.Sorted := True;
  precombined := TStringList.Create; precombined.Sorted := True;
  nOff := 0; nAlready := 0; nPre := 0; nManual := 0; nSwapped := 0;
  if not FileExists(ScriptsPath + LIST_NAME) then begin
    AddMessage('ERROR: ' + ScriptsPath + LIST_NAME + ' not found.');
    Exit;
  end;
  raw := TStringList.Create;
  raw.LoadFromFile(ScriptsPath + LIST_NAME);
  for i := 0 to raw.Count - 1 do begin
    line := Trim(raw[i]);
    if LowerCase(Copy(line, 1, 5)) = 'form:' then begin
      if Pos('=>', line) > 0 then begin
        forms.Add(LowerCase(Trim(Copy(line, 1, Pos('=>', line) - 1))));
        models.Add(Trim(Copy(line, Pos('=>', line) + 2, Length(line))));
      end else begin
        forms.Add(LowerCase(line));
        models.Add('');
      end;
    end;
  end;
  raw.Free;
  if forms.Count = 0 then begin
    AddMessage('The list has no entries yet (fill it from the survey).');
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
      ScanSig(f, 'STAT'); ScanSig(f, 'MSTT'); ScanSig(f, 'SCOL');
      ScanSig(f, 'FURN'); ScanSig(f, 'TXST'); ScanSig(f, 'PKIN');
      ScanSig(f, 'MISC'); ScanSig(f, 'CONT');
    end;
  end;
  AddMessage('Switched off: ' + IntToStr(nOff) + '. Already off: ' + IntToStr(nAlready) +
             '. Inside merged meshes (left to the material blanking): ' + IntToStr(nPre) +
             '. Containers given a harmless look: ' + IntToStr(nSwapped) +
             '. Manual look: ' + IntToStr(nManual) + '.');
  AddMessage('Nothing is saved until you close FO4Edit and tick ' + PATCH_NAME + '.');
  forms.Free; models.Free; scannedCells.Free; precombined.Free;
end;

end.
