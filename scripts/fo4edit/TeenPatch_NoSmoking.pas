{
  Teen Patch - characters smoking off where possible (DRAFT, test on the PC).

  Reads "teen-patch-smoking.txt": one record per line as form:<plugin>:<6-digit id>
  (picked from the survey's TeenSurvey_smoking.csv). For each:
    IDLE (an animation)         copy into TeenPatch.esp + a never-true condition
                                (GetRandomPercent == -1), so it's never chosen
    IDLM / FURN (marker/chair)  every placed copy that is NOT inside a precombined
                                mesh is switched off (Initially Disabled) in the patch;
                                the precombined ones are listed, not touched
  Writes ONLY to TeenPatch.esp. Nothing is deleted.
}
unit userscript;

const
  PATCH_NAME = 'TeenPatch.esp';
  LIST_NAME  = 'teen-patch-smoking.txt';

var
  forms: TStringList;
  scannedCells, precombined: TStringList;
  patch: IInterface;
  nIdle, nRefsOff, nRefsPre, nManual: Integer;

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

function CopyToPatch(w: IInterface): IInterface;
begin
  if GetFileName(GetFile(w)) = GetFileName(patch) then
    Result := w
  else begin
    AddRequiredElementMasters(w, patch, False);
    Result := wbCopyElementToFile(w, patch, False, True);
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

procedure BlockIdle(r: IInterface);
var
  o, conds, c: IInterface;
begin
  o := CopyToPatch(WinningOverride(r));
  conds := ElementByName(o, 'Conditions');
  if Assigned(conds) and (ElementCount(conds) > 0) then begin
    if Pos('Or', GetElementEditValues(ElementByIndex(conds, ElementCount(conds) - 1), 'CTDA\Type')) > 0 then begin
      nManual := nManual + 1;
      AddMessage('Needs a manual look (OR-linked conditions): ' + EditorID(r));
      Exit;
    end;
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
  nIdle := nIdle + 1;
end;

procedure DisableRefs(obj: IInterface);
var
  i: Integer;
  ref, o: IInterface;
begin
  for i := 0 to ReferencedByCount(obj) - 1 do begin
    ref := ReferencedByIndex(obj, i);
    if (Signature(ref) = 'REFR') and IsMaster(ref) then
      if FormID(LinksTo(ElementBySignature(ref, 'NAME'))) = FormID(obj) then begin
        if InPrecombine(ref) then
          nRefsPre := nRefsPre + 1
        else if not GetIsInitiallyDisabled(WinningOverride(ref)) then begin
          o := CopyToPatch(WinningOverride(ref));
          SetIsInitiallyDisabled(o, True);
          nRefsOff := nRefsOff + 1;
        end;
      end;
  end;
end;

procedure ScanSig(f: IInterface; sig: string);
var
  j: Integer;
  g, r: IInterface;
  key: string;
begin
  g := GroupBySignature(f, sig);
  if not Assigned(g) then Exit;
  for j := 0 to ElementCount(g) - 1 do begin
    r := ElementByIndex(g, j);
    if IsMaster(r) then begin
      key := LowerCase('form:' + GetFileName(f) + ':' + IntToHex(FormID(r) and $00FFFFFF, 6));
      if forms.IndexOf(key) >= 0 then begin
        if sig = 'IDLE' then BlockIdle(r) else DisableRefs(r);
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
  scannedCells := TStringList.Create; scannedCells.Sorted := True;
  precombined := TStringList.Create; precombined.Sorted := True;
  nIdle := 0; nRefsOff := 0; nRefsPre := 0; nManual := 0;
  if not FileExists(ScriptsPath + LIST_NAME) then begin
    AddMessage('ERROR: ' + ScriptsPath + LIST_NAME + ' not found.');
    Exit;
  end;
  raw := TStringList.Create;
  raw.LoadFromFile(ScriptsPath + LIST_NAME);
  for i := 0 to raw.Count - 1 do begin
    line := LowerCase(Trim(raw[i]));
    if Copy(line, 1, 5) = 'form:' then forms.Add(line);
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
      ScanSig(f, 'IDLE');
      ScanSig(f, 'IDLM');
      ScanSig(f, 'FURN');
    end;
  end;
  AddMessage('Animations blocked: ' + IntToStr(nIdle) + '. Placed markers/furniture switched off: ' +
             IntToStr(nRefsOff) + '. Left alone (inside precombined meshes): ' + IntToStr(nRefsPre) +
             '. Needs a manual look: ' + IntToStr(nManual) + '.');
  AddMessage('Nothing is saved until you close FO4Edit and tick ' + PATCH_NAME + '.');
  forms.Free; scannedCells.Free; precombined.Free;
end;

end.
