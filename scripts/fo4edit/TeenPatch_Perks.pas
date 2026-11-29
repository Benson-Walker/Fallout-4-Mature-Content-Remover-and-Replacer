{
  Teen Patch - perks (DRAFT, test on the PC).

  For each perk in "teen-patch-perks.txt": copies its winning version into
  TeenPatch.esp, optionally removes all its effects (so it does nothing), optionally
  LOCKS it (level requirement raised to the field's maximum AND a never-true
  condition, GetRandomPercent == -1, so it can't be picked at any level), and
  optionally gives it a new name and description. Writes ONLY to TeenPatch.esp.

  The list file (next to this script), one perk RANK per line, # = comment:
      <editor id> | <strip|keep|strip-lock|lock> | <new name or -> | <new description or ->
  "-" keeps the current text. Each rank of a perk is its own record, so each needs
  a line. Editor ids come from the survey (TeenSurvey_perks.csv).

  Messages show editor ids and counts only.
}
unit userscript;

const
  PATCH_NAME = 'TeenPatch.esp';
  LIST_NAME  = 'teen-patch-perks.txt';

var
  edids, strip, names, descs, used: TStringList;
  patch: IInterface;
  nDone: Integer;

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

{ n-th '|'-separated field, trimmed }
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
  for i := 0 to raw.Count - 1 do begin
    line := Trim(raw[i]);
    if (line <> '') and (Copy(line, 1, 1) <> '#') then begin
      if Part(line, 4) = '' then
        AddMessage('WARNING: line ' + IntToStr(i + 1) + ' needs 4 fields')
      else begin
        edids.Add(LowerCase(Part(line, 1)));
        strip.Add(LowerCase(Part(line, 2)));
        names.Add(Part(line, 3));
        descs.Add(Part(line, 4));
        used.Add('0');
      end;
    end;
  end;
  raw.Free;
  Result := edids.Count > 0;
end;

{ Never-true condition so the perk can't be taken. False if OR-linked conditions make it unsafe. }
function AddBlocker(o: IInterface): Boolean;
var
  conds, c: IInterface;
begin
  Result := False;
  conds := ElementByName(o, 'Conditions');
  if Assigned(conds) and (ElementCount(conds) > 0) then begin
    if Pos('Or', GetElementEditValues(ElementByIndex(conds, ElementCount(conds) - 1), 'CTDA\Type')) > 0 then Exit;
    c := ElementAssign(conds, HighInteger, nil, False);
  end else begin
    conds := Add(o, 'Conditions', True);
    c := ElementByIndex(conds, 0);
  end;
  SetElementEditValues(c, 'CTDA\Function', 'GetRandomPercent');
  if Assigned(ElementByPath(c, 'CTDA\Comparison Value')) then
    SetElementEditValues(c, 'CTDA\Comparison Value', '-1')
  else
    SetElementEditValues(c, 'CTDA\Comparison Value - Float', '-1');
  Result := True;
end;

procedure Handle(r: IInterface; idx: Integer);
var
  w, o, eff: IInterface;
begin
  used[idx] := '1';
  w := WinningOverride(r);
  if GetFileName(GetFile(w)) = GetFileName(patch) then
    o := w
  else begin
    AddRequiredElementMasters(w, patch, False);
    o := wbCopyElementToFile(w, patch, False, True);
  end;
  if Pos('strip', strip[idx]) > 0 then begin
    eff := ElementByName(o, 'Effects');
    if Assigned(eff) then Remove(eff);
  end;
  if Pos('lock', strip[idx]) > 0 then begin
    { Highest level the field holds: try the 16-bit maximum, then the 8-bit one. }
    if Assigned(ElementByPath(o, 'DATA\Level')) then begin
      SetElementEditValues(o, 'DATA\Level', '65535');
      if GetElementEditValues(o, 'DATA\Level') <> '65535' then
        SetElementEditValues(o, 'DATA\Level', '255');
      AddMessage('    level requirement now ' + GetElementEditValues(o, 'DATA\Level'));
    end else
      AddMessage('    WARNING: no DATA\Level field found - check this perk by hand');
    if not AddBlocker(o) then
      AddMessage('    WARNING: OR-linked conditions - lock condition NOT added, check by hand');
  end;
  if names[idx] <> '-' then SetElementEditValues(o, 'FULL', names[idx]);
  if descs[idx] <> '-' then SetElementEditValues(o, 'DESC', descs[idx]);
  nDone := nDone + 1;
  AddMessage('  ' + EditorID(r) + ': ' + strip[idx]);
end;

function Initialize: Integer;
var
  i, j, idx: Integer;
  f, g, r: IInterface;
begin
  Result := 0;
  edids := TStringList.Create; strip := TStringList.Create; names := TStringList.Create;
  descs := TStringList.Create; used := TStringList.Create;
  nDone := 0;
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
        if GetFileName(f) <> PATCH_NAME then begin
          g := GroupBySignature(f, 'PERK');
          if Assigned(g) then
            for j := 0 to ElementCount(g) - 1 do begin
              r := ElementByIndex(g, j);
              if IsMaster(r) then begin
                idx := edids.IndexOf(LowerCase(EditorID(r)));
                if idx >= 0 then Handle(r, idx);
              end;
            end;
        end;
      end;
      for i := 0 to used.Count - 1 do
        if used[i] = '0' then AddMessage('NOT FOUND: ' + edids[i]);
      AddMessage('Perks changed: ' + IntToStr(nDone) + '. Nothing is saved until you close FO4Edit and tick ' + PATCH_NAME + '.');
    end;
  end;
  edids.Free; strip.Free; names.Free; descs.Free; used.Free;
end;

end.
