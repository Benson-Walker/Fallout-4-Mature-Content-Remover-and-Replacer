{
  Teen Patch - subtitles to match the voice mutes.

  Reads "subtitle_edits.tsv" (written by scripts/textscan/textscan.py; MATURE
  MATERIAL: copy it into "Edit Scripts" without opening it). Columns: plugin,
  local_id, response, new_text. For each listed dialogue line it copies the winning
  version of the dialogue entry into TeenPatch.esp and sets that response's subtitle
  (NAM1) to new_text. Writes ONLY to TeenPatch.esp. Safe to run again.

  The Messages tab shows counts only (no dialogue text), plus any listed line it
  couldn't find. Nothing is saved until you close FO4Edit and tick TeenPatch.esp.

  Run it: load the whole Teen profile in FO4Edit, right-click any plugin >
  Apply Script > TeenPatch_Subtitles.
}
unit userscript;

const
  PATCH_NAME = 'TeenPatch.esp';
  LIST_NAME  = 'subtitle_edits.tsv';

var
  keys, texts, used: TStringList;
  patch: IInterface;
  nChanged, nSame: Integer;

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

{ Split "a<TAB>b<TAB>c<TAB>rest" - the 4th field keeps any further text. }
function Field(line: string; n: Integer): string;
var
  i, p: Integer;
  rest: string;
begin
  rest := line;
  for i := 1 to n - 1 do begin
    p := Pos(#9, rest);
    if p = 0 then begin
      Result := '';
      Exit;
    end;
    rest := Copy(rest, p + 1, Length(rest));
  end;
  if n < 4 then begin
    p := Pos(#9, rest);
    if p > 0 then rest := Copy(rest, 1, p - 1);
  end;
  Result := rest;
end;

function LoadList: Boolean;
var
  raw: TStringList;
  i: Integer;
  line: string;
begin
  Result := False;
  if not FileExists(ScriptsPath + LIST_NAME) then begin
    AddMessage('ERROR: ' + ScriptsPath + LIST_NAME + ' not found.');
    Exit;
  end;
  raw := TStringList.Create;
  raw.LoadFromFile(ScriptsPath + LIST_NAME);
  for i := 1 to raw.Count - 1 do begin          { line 0 is the header }
    line := raw[i];
    if Trim(line) <> '' then begin
      keys.Add(LowerCase(Field(line, 1) + ':' + Field(line, 2) + ':' + Field(line, 3)));
      texts.Add(StringReplace(Field(line, 4), '\\', '\', [rfReplaceAll]));
      used.Add('0');
    end;
  end;
  raw.Free;
  AddMessage(IntToStr(keys.Count) + ' subtitle edits in the list.');
  Result := keys.Count > 0;
end;

procedure EditInfo(info: IInterface);
var
  w, o, resp, one: IInterface;
  k, idx: Integer;
  plugin, lid, num, cur: string;
  copied: Boolean;
begin
  plugin := GetFileName(GetFile(info));
  lid := IntToHex(FormID(info) and $00FFFFFF, 6);
  w := WinningOverride(info);
  resp := ElementByName(w, 'Responses');
  if not Assigned(resp) then Exit;
  copied := False;
  o := nil;
  for k := 0 to ElementCount(resp) - 1 do begin
    num := GetElementEditValues(ElementByIndex(resp, k), 'TRDA\Response number');
    if num = '' then num := IntToStr(k + 1);
    idx := keys.IndexOf(LowerCase(plugin + ':' + lid + ':' + num));
    if idx >= 0 then begin
      used[idx] := '1';
      if not copied then begin
        if GetFileName(GetFile(w)) = GetFileName(patch) then
          o := w
        else begin
          AddRequiredElementMasters(w, patch, False);
          o := wbCopyElementToFile(w, patch, False, True);
        end;
        copied := True;
      end;
      one := ElementByIndex(ElementByName(o, 'Responses'), k);
      cur := GetElementEditValues(one, 'NAM1');
      if cur = texts[idx] then
        nSame := nSame + 1
      else begin
        SetElementEditValues(one, 'NAM1', texts[idx]);
        nChanged := nChanged + 1;
      end;
    end;
  end;
end;

procedure ScanFile(f: IInterface);
var
  g, d, cg, info: IInterface;
  i, j: Integer;
begin
  g := GroupBySignature(f, 'DIAL');
  if not Assigned(g) then Exit;
  for i := 0 to ElementCount(g) - 1 do begin
    d := ElementByIndex(g, i);
    if Signature(d) = 'DIAL' then begin
      cg := ChildGroup(d);
      if Assigned(cg) then
        for j := 0 to ElementCount(cg) - 1 do begin
          info := ElementByIndex(cg, j);
          if (Signature(info) = 'INFO') and IsMaster(info) then
            EditInfo(info);
        end;
    end;
  end;
end;

function Initialize: Integer;
var
  i, missing: Integer;
  f: IInterface;
begin
  Result := 0;
  keys := TStringList.Create;
  texts := TStringList.Create;
  used := TStringList.Create;
  nChanged := 0;
  nSame := 0;
  if LoadList then begin
    patch := FindLoadedFile(PATCH_NAME);
    if not Assigned(patch) then begin
      if FileExists(DataPath + PATCH_NAME) then
        AddMessage('ERROR: ' + PATCH_NAME + ' exists but is not loaded. Load it and run again.')
      else
        patch := AddNewFileName(PATCH_NAME, True);
    end;
    if Assigned(patch) then begin
      for i := 0 to FileCount - 1 do begin
        f := FileByIndex(i);
        if GetFileName(f) <> PATCH_NAME then ScanFile(f);
      end;
      missing := 0;
      for i := 0 to used.Count - 1 do
        if used[i] = '0' then begin
          missing := missing + 1;
          AddMessage('NOT FOUND: ' + keys[i]);    { ids only, no dialogue text }
        end;
      AddMessage('Subtitles changed: ' + IntToStr(nChanged) + '. Already matching: ' + IntToStr(nSame) +
                 '. Not found: ' + IntToStr(missing) + '.');
      AddMessage('Nothing is saved until you close FO4Edit and tick ' + PATCH_NAME + '.');
    end;
  end;
  keys.Free;
  texts.Free;
  used.Free;
end;

end.
