{
  Teen Patch - hide flirt and romance dialogue options (DRAFT, test on the PC).

  For each dialogue entry picked by "teen-patch-hide-dialogue.txt" it copies the
  winning version into TeenPatch.esp and adds a condition that can never be true
  (GetRandomPercent == -1), so the option never shows up. Writes ONLY to
  TeenPatch.esp. Nothing is deleted, so turning the patch off brings it all back.

  The list file (next to this script), one per line, # = comment:
      prompt: flirt                 any player option whose dialogue-wheel prompt contains this
      form:Fallout4.esm:0A1B2C      one specific dialogue entry (from the survey / scan)

  Safety: if an entry's last existing condition is OR-linked, adding ours wouldn't
  block it; those are listed as "needs a manual look" and left alone.

  Messages show ids and counts only (no dialogue text).
}
unit userscript;

const
  PATCH_NAME = 'TeenPatch.esp';
  LIST_NAME  = 'teen-patch-hide-dialogue.txt';

var
  prompts, forms: TStringList;
  patch: IInterface;
  nHidden, nAlready, nManual: Integer;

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
      if LowerCase(Copy(line, 1, 7)) = 'prompt:' then
        prompts.Add(LowerCase(Trim(Copy(line, 8, Length(line)))))
      else if LowerCase(Copy(line, 1, 5)) = 'form:' then
        forms.Add(LowerCase(Trim(line)))
      else
        AddMessage('WARNING: ignored line ' + IntToStr(i + 1));
    end;
  end;
  raw.Free;
  AddMessage(IntToStr(prompts.Count) + ' prompt words, ' + IntToStr(forms.Count) + ' specific entries.');
  Result := (prompts.Count + forms.Count) > 0;
end;

{ True if the record already carries our never-true condition. }
function HasBlocker(r: IInterface): Boolean;
var
  conds, c: IInterface;
  i: Integer;
begin
  Result := False;
  conds := ElementByName(r, 'Conditions');
  if not Assigned(conds) then Exit;
  for i := 0 to ElementCount(conds) - 1 do begin
    c := ElementByIndex(conds, i);
    if (GetElementEditValues(c, 'CTDA\Function') = 'GetRandomPercent') and
       ((Copy(GetElementEditValues(c, 'CTDA\Comparison Value'), 1, 2) = '-1') or
        (Copy(GetElementEditValues(c, 'CTDA\Comparison Value - Float'), 1, 2) = '-1')) then begin
      Result := True;
      Exit;
    end;
  end;
end;

{ 0 = added, 1 = already there, 2 = needs a manual look (OR-linked conditions) }
function AddBlocker(r: IInterface): Integer;
var
  conds, c: IInterface;
begin
  if HasBlocker(r) then begin
    Result := 1;
    Exit;
  end;
  conds := ElementByName(r, 'Conditions');
  if Assigned(conds) and (ElementCount(conds) > 0) then begin
    if Pos('Or', GetElementEditValues(ElementByIndex(conds, ElementCount(conds) - 1), 'CTDA\Type')) > 0 then begin
      Result := 2;
      Exit;
    end;
    c := ElementAssign(conds, HighInteger, nil, False);
  end else begin
    conds := Add(r, 'Conditions', True);
    c := ElementByIndex(conds, 0);
  end;
  SetElementEditValues(c, 'CTDA\Function', 'GetRandomPercent');
  if Assigned(ElementByPath(c, 'CTDA\Comparison Value')) then
    SetElementEditValues(c, 'CTDA\Comparison Value', '-1')
  else
    SetElementEditValues(c, 'CTDA\Comparison Value - Float', '-1');
  Result := 0;
end;

function Wanted(info, w: IInterface): Boolean;
var
  i: Integer;
  prompt, key: string;
begin
  key := LowerCase('form:' + GetFileName(GetFile(info)) + ':' + IntToHex(FormID(info) and $00FFFFFF, 6));
  Result := forms.IndexOf(key) >= 0;
  if Result then Exit;
  prompt := LowerCase(GetElementEditValues(w, 'RNAM'));
  if prompt = '' then Exit;
  for i := 0 to prompts.Count - 1 do
    if Pos(prompts[i], prompt) > 0 then begin
      Result := True;
      Exit;
    end;
end;

procedure Handle(info: IInterface);
var
  w, o: IInterface;
  res: Integer;
begin
  w := WinningOverride(info);
  if not Wanted(info, w) then Exit;
  if HasBlocker(w) then begin
    nAlready := nAlready + 1;
    Exit;
  end;
  if GetFileName(GetFile(w)) = GetFileName(patch) then
    o := w
  else begin
    AddRequiredElementMasters(w, patch, False);
    o := wbCopyElementToFile(w, patch, False, True);
  end;
  res := AddBlocker(o);
  if res = 0 then
    nHidden := nHidden + 1
  else if res = 1 then
    nAlready := nAlready + 1
  else begin
    nManual := nManual + 1;
    AddMessage('Needs a manual look (OR-linked conditions): ' + GetFileName(GetFile(info)) + ':' +
               IntToHex(FormID(info) and $00FFFFFF, 6));
    if GetFileName(GetFile(w)) <> GetFileName(patch) then Remove(o);   { don't leave an unchanged copy in the patch }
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
          if (Signature(info) = 'INFO') and IsMaster(info) then Handle(info);
        end;
    end;
  end;
end;

function Initialize: Integer;
var
  i: Integer;
  f: IInterface;
begin
  Result := 0;
  prompts := TStringList.Create;
  forms := TStringList.Create;
  nHidden := 0; nAlready := 0; nManual := 0;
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
      AddMessage('Hidden: ' + IntToStr(nHidden) + '. Already hidden: ' + IntToStr(nAlready) +
                 '. Needs a manual look: ' + IntToStr(nManual) + '.');
      AddMessage('Nothing is saved until you close FO4Edit and tick ' + PATCH_NAME + '.');
    end;
  end;
  prompts.Free;
  forms.Free;
end;

end.
