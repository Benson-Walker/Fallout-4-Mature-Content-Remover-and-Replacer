{
  Teen Patch - step 2: rename alcohol and tobacco items.

  Writes ONLY to TeenPatch.esp (created if missing, ESL-flagged). Never edits
  Fallout4.esm, the DLC files or any other plugin. For each item it copies the
  winning version (so other mods' changes are kept) into TeenPatch.esp and
  changes only its name (FULL).

  The rename list is "teen-patch-names.txt" next to this script, one per line:
      Old name => New name                    (matched on the ORIGINAL name, any case)
      form:Fallout4.esm:0A1B2C => New name    (matched on plugin + local id from step 1)
  Lines starting with # are ignored.

  Matching is on the record's original name in its own plugin, so running it
  again is safe: already-renamed items are just updated.

  Afterwards the Messages tab lists: every rename, and every line of the list
  that matched NOTHING (fix those names from step 1's CSV and run again).
  Nothing is saved until you close FO4Edit and tick TeenPatch.esp.

  Run it: load the whole Teen profile in FO4Edit, right-click any plugin >
  Apply Script > TeenPatch_Rename.
}
unit userscript;

const
  PATCH_NAME = 'TeenPatch.esp';
  LIST_NAME  = 'teen-patch-names.txt';

var
  keys, values, hits: TStringList;
  patch: IInterface;
  renamed, unchanged: Integer;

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

function LoadList: Boolean;
var
  raw: TStringList;
  i, p: Integer;
  line, k, v: string;
begin
  Result := False;
  if not FileExists(ScriptsPath + LIST_NAME) then begin
    AddMessage('ERROR: ' + ScriptsPath + LIST_NAME + ' not found.');
    Exit;
  end;
  raw := TStringList.Create;
  raw.LoadFromFile(ScriptsPath + LIST_NAME);
  for i := 0 to raw.Count - 1 do begin
    line := Trim(raw[i]);
    if (line <> '') and (Copy(line, 1, 1) <> '#') then begin
      p := Pos('=>', line);
      if p = 0 then
        AddMessage('WARNING: line ' + IntToStr(i + 1) + ' has no "=>": ' + line)
      else begin
        k := Trim(Copy(line, 1, p - 1));
        v := Trim(Copy(line, p + 2, Length(line)));
        if (k = '') or (v = '') then
          AddMessage('WARNING: line ' + IntToStr(i + 1) + ' is incomplete: ' + line)
        else begin
          keys.Add(LowerCase(k));
          values.Add(v);
          hits.Add('0');
        end;
      end;
    end;
  end;
  raw.Free;
  AddMessage(IntToStr(keys.Count) + ' renames in the list.');
  Result := keys.Count > 0;
end;

{ Index in the list for this original record, or -1. }
function MatchIndex(r: IInterface): Integer;
var
  byForm, byName: string;
begin
  byForm := LowerCase('form:' + GetFileName(GetFile(r)) + ':' + IntToHex(FormID(r) and $00FFFFFF, 6));
  Result := keys.IndexOf(byForm);
  if Result >= 0 then Exit;
  byName := LowerCase(Trim(GetElementEditValues(r, 'FULL')));
  if byName <> '' then
    Result := keys.IndexOf(byName);
end;

procedure Rename(r: IInterface; idx: Integer);
var
  w, o: IInterface;
  newName, oldName: string;
begin
  newName := values[idx];
  hits[idx] := IntToStr(StrToInt(hits[idx]) + 1);
  w := WinningOverride(r);
  if GetFileName(GetFile(w)) = GetFileName(patch) then
    o := w
  else begin
    AddRequiredElementMasters(w, patch, False);
    o := wbCopyElementToFile(w, patch, False, True);
  end;
  oldName := GetElementEditValues(o, 'FULL');
  if oldName = newName then
    unchanged := unchanged + 1
  else begin
    SetElementEditValues(o, 'FULL', newName);
    renamed := renamed + 1;
    AddMessage('  ' + Signature(r) + ' ' + GetFileName(GetFile(r)) + ':' +
               IntToHex(FormID(r) and $00FFFFFF, 6) + '  "' + oldName + '" -> "' + newName + '"');
  end;
end;

procedure ScanGroup(f: IInterface; sig: string);
var
  g, r: IInterface;
  i, idx: Integer;
begin
  g := GroupBySignature(f, sig);
  if not Assigned(g) then Exit;
  for i := 0 to ElementCount(g) - 1 do begin
    r := ElementByIndex(g, i);
    if IsMaster(r) then begin
      idx := MatchIndex(r);
      if idx >= 0 then Rename(r, idx);
    end;
  end;
end;

function Initialize: Integer;
var
  i: Integer;
  f: IInterface;
begin
  Result := 0;
  keys := TStringList.Create;
  values := TStringList.Create;
  hits := TStringList.Create;
  renamed := 0;
  unchanged := 0;

  if LoadList then begin
    patch := FindLoadedFile(PATCH_NAME);
    if not Assigned(patch) then begin
      if FileExists(DataPath + PATCH_NAME) then
        AddMessage('ERROR: ' + PATCH_NAME + ' exists but is not loaded. Load it in FO4Edit and run again.')
      else
        { Second argument = make it an ESL-flagged plugin (doesn't use a full load-order slot). }
        patch := AddNewFileName(PATCH_NAME, True);
    end;

    if Assigned(patch) then begin
      for i := 0 to FileCount - 1 do begin
        f := FileByIndex(i);
        if GetFileName(f) <> PATCH_NAME then begin
          ScanGroup(f, 'ALCH');
          ScanGroup(f, 'MISC');
        end;
      end;

      AddMessage('Renamed: ' + IntToStr(renamed) + '. Already had the new name: ' + IntToStr(unchanged) + '.');
      for i := 0 to keys.Count - 1 do
        if hits[i] = '0' then
          AddMessage('NOT FOUND (nothing renamed): "' + keys[i] + '" => "' + values[i] + '"');
      AddMessage('Done. Nothing is saved until you close FO4Edit and tick ' + PATCH_NAME + '.');
    end;
  end;

  keys.Free;
  values.Free;
  hits.Free;
end;

end.
