{
  Teen Patch - white undergarments instead of painted-on underwear (decision 20; DRAFT,
  test on the PC).

  Reads "teen-patch-undergarments.txt", one skin per line, fields separated by |:
      <skin ARMO> | <its torso ARMA to replace> | <garment ARMA to base it on> | <male model> | <female model>
  (records as form:<plugin>:<6-digit id>, from the survey's TeenSurvey_skins.csv;
  models from build_undergarments.py's teen-undergarments-models.txt).

  For each line it creates ONE new armor-addon record in TeenPatch.esp: a copy of the
  garment's addon, given the torso's race, extra races, body slots and first-person
  models, and pointed at the white models. Then the skin's override in the patch uses
  that new addon instead of its torso. Shown only when nothing covers the body slot,
  instantly; the real garment and the game's own skin records are untouched.
  Writes ONLY to TeenPatch.esp. Messages show ids and counts only.
}
unit userscript;

const
  PATCH_NAME = 'TeenPatch.esp';
  LIST_NAME  = 'teen-patch-undergarments.txt';

var
  patch: IInterface;
  nDone, nBad: Integer;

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

function Part(line: string; n: Integer): string;
var
  i, p: Integer;
  rest: string;
begin
  rest := line + '|';
  Result := '';
  for i := 1 to n do begin
    p := Pos('|', rest);
    if p = 0 then Exit;
    Result := Trim(Copy(rest, 1, p - 1));
    rest := Copy(rest, p + 1, Length(rest));
  end;
end;

function FindRecord(key, sig: string): IInterface;
var
  i, j: Integer;
  g, r: IInterface;
begin
  Result := nil;
  key := LowerCase(key);
  for i := 0 to FileCount - 1 do begin
    g := GroupBySignature(FileByIndex(i), sig);
    if Assigned(g) then
      for j := 0 to ElementCount(g) - 1 do begin
        r := ElementByIndex(g, j);
        if IsMaster(r) and (LowerCase('form:' + GetFileName(GetFile(r)) + ':' +
                                      IntToHex(FormID(r) and $00FFFFFF, 6)) = key) then begin
          Result := r;
          Exit;
        end;
      end;
  end;
end;

procedure CopyField(fromRec, toRec: IInterface; name: string);
var
  e: IInterface;
begin
  e := ElementByName(toRec, name);
  if Assigned(e) then Remove(e);
  e := ElementByName(fromRec, name);
  if Assigned(e) then wbCopyElementToRecord(e, toRec, False, True);
end;

function Repoint(e, src, dst: IInterface): Integer;
var
  i: Integer;
  c, l: IInterface;
begin
  Result := 0;
  for i := 0 to ElementCount(e) - 1 do begin
    c := ElementByIndex(e, i);
    l := LinksTo(c);
    if Assigned(l) and (FormID(MasterOrSelf(l)) = FormID(src)) then begin
      SetEditValue(c, IntToHex(GetLoadOrderFormID(dst), 8));
      Result := Result + 1;
    end else
      Result := Result + Repoint(c, src, dst);
  end;
end;

procedure Handle(line: string; n: Integer);
var
  skin, torso, garment, torsoW, na, skinO: IInterface;
  changed: Integer;
begin
  skin := FindRecord(Part(line, 1), 'ARMO');
  torso := FindRecord(Part(line, 2), 'ARMA');
  garment := FindRecord(Part(line, 3), 'ARMA');
  if not Assigned(skin) or not Assigned(torso) or not Assigned(garment) or
     (Part(line, 4) = '') or (Part(line, 5) = '') then begin
    nBad := nBad + 1;
    AddMessage('NOT FOUND or incomplete line ' + IntToStr(n));
    Exit;
  end;
  torsoW := WinningOverride(torso);
  AddRequiredElementMasters(WinningOverride(garment), patch, False);
  AddRequiredElementMasters(torsoW, patch, False);
  na := wbCopyElementToFile(WinningOverride(garment), patch, True, True);    { a NEW record }
  SetElementEditValues(na, 'EDID', 'TeenUndergarment' + IntToStr(n));
  SetElementEditValues(na, 'RNAM', GetElementEditValues(torsoW, 'RNAM'));
  CopyField(torsoW, na, 'Additional Races');
  CopyField(torsoW, na, 'BOD2');
  CopyField(torsoW, na, 'Male 1st Person');
  CopyField(torsoW, na, 'Female 1st Person');
  SetElementEditValues(na, 'Male world model\MOD2', Part(line, 4));
  SetElementEditValues(na, 'Female world model\MOD3', Part(line, 5));

  AddRequiredElementMasters(WinningOverride(skin), patch, False);
  if GetFileName(GetFile(WinningOverride(skin))) = GetFileName(patch) then
    skinO := WinningOverride(skin)
  else
    skinO := wbCopyElementToFile(WinningOverride(skin), patch, False, True);
  changed := Repoint(skinO, torso, na);
  if changed = 0 then begin
    nBad := nBad + 1;
    AddMessage('Line ' + IntToStr(n) + ': the skin does not use that torso part - check the ids');
  end else
    nDone := nDone + 1;
end;

function Initialize: Integer;
var
  i, n: Integer;
  raw: TStringList;
  line: string;
begin
  Result := 0;
  nDone := 0; nBad := 0;
  if not FileExists(ScriptsPath + LIST_NAME) then begin
    AddMessage('ERROR: ' + ScriptsPath + LIST_NAME + ' not found.');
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
  raw := TStringList.Create;
  raw.LoadFromFile(ScriptsPath + LIST_NAME);
  n := 0;
  for i := 0 to raw.Count - 1 do begin
    line := Trim(raw[i]);
    if Copy(line, 1, 5) = 'form:' then begin
      n := n + 1;
      Handle(line, n);
    end;
  end;
  raw.Free;
  AddMessage('Skins changed: ' + IntToStr(nDone) + '. Problems: ' + IntToStr(nBad) + '.');
  AddMessage('Nothing is saved until you close FO4Edit and tick ' + PATCH_NAME + '.');
end;

end.
