{
  Teen Patch - edit swearing/slurs/sexual words out of every OTHER text field
  (terminals, notes, books, holotapes, messages, names, dialogue-wheel prompts).
  DRAFT, test on the PC. Spoken-line subtitles are TeenPatch_Subtitles.pas.

  Reads "text_edits.tsv" (from scripts/textscan/textscan.py; MATURE MATERIAL: copy it
  into "Edit Scripts" without opening it). Columns: sig, plugin, local_id, field, new_text.
  field is either RNAM (a dialogue prompt) or "<child positions>|<field name>" as
  written by TeenPatch_ExportText.pas, e.g. 3/0/1|BTXT - Text. The positions find the
  exact field; the name is checked as well, so an edit never lands on the wrong field.
  Writes ONLY to TeenPatch.esp. Messages show ids and counts only.
}
unit userscript;

const
  PATCH_NAME = 'TeenPatch.esp';
  LIST_NAME  = 'text_edits.tsv';

var
  keys, fields, texts, used, sigs: TStringList;
  patch: IInterface;
  nChanged, nSame, nMismatch: Integer;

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
  if n < 5 then begin
    p := Pos(#9, rest);
    if p > 0 then rest := Copy(rest, 1, p - 1);
  end;
  Result := rest;
end;

{ Follow "3/0/1|Name" from the record; nil if the path or the name doesn't match. }
function ByPositions(rec: IInterface; f: string): IInterface;
var
  p: Integer;
  chain, fieldName, step: string;
  e: IInterface;
begin
  Result := nil;
  p := Pos('|', f);
  if p = 0 then Exit;
  chain := Copy(f, 1, p - 1) + '/';
  fieldName := Copy(f, p + 1, Length(f));
  e := rec;
  while chain <> '' do begin
    p := Pos('/', chain);
    step := Copy(chain, 1, p - 1);
    chain := Copy(chain, p + 1, Length(chain));
    if StrToIntDef(step, -1) < 0 then Exit;
    if StrToIntDef(step, -1) >= ElementCount(e) then Exit;
    e := ElementByIndex(e, StrToIntDef(step, -1));
  end;
  if Name(e) = fieldName then Result := e;
end;

procedure Apply(r: IInterface);
var
  key: string;
  i: Integer;
  w, o, e: IInterface;
  copied: Boolean;
begin
  key := LowerCase(GetFileName(GetFile(r)) + ':' + Signature(r) + ':' + IntToHex(FormID(r) and $00FFFFFF, 6));
  if keys.IndexOf(key) < 0 then Exit;
  w := WinningOverride(r);
  copied := False;
  o := nil;
  for i := 0 to keys.Count - 1 do
    if keys[i] = key then begin
      used[i] := '1';
      if not copied then begin
        if GetFileName(GetFile(w)) = GetFileName(patch) then
          o := w
        else begin
          AddRequiredElementMasters(w, patch, False);
          o := wbCopyElementToFile(w, patch, False, True);
        end;
        copied := True;
      end;
      if fields[i] = 'rnam' then
        e := ElementBySignature(o, 'RNAM')
      else
        e := ByPositions(o, fields[i]);
      if not Assigned(e) then begin
        nMismatch := nMismatch + 1;
        AddMessage('Field not found (record changed since the export?): ' + key);
      end else if GetEditValue(e) = texts[i] then
        nSame := nSame + 1
      else begin
        SetEditValue(e, texts[i]);
        nChanged := nChanged + 1;
      end;
    end;
end;

procedure ScanGroup(f: IInterface; sig: string);
var
  g, d, cg, r: IInterface;
  i, j: Integer;
begin
  if sig = 'INFO' then begin
    g := GroupBySignature(f, 'DIAL');
    if not Assigned(g) then Exit;
    for i := 0 to ElementCount(g) - 1 do begin
      d := ElementByIndex(g, i);
      if Signature(d) = 'DIAL' then begin
        cg := ChildGroup(d);
        if Assigned(cg) then
          for j := 0 to ElementCount(cg) - 1 do begin
            r := ElementByIndex(cg, j);
            if (Signature(r) = 'INFO') and IsMaster(r) then Apply(r);
          end;
      end;
    end;
    Exit;
  end;
  g := GroupBySignature(f, sig);
  if not Assigned(g) then Exit;
  for i := 0 to ElementCount(g) - 1 do begin
    r := ElementByIndex(g, i);
    if (Signature(r) = sig) and IsMaster(r) then Apply(r);
  end;
end;

function Initialize: Integer;
var
  raw: TStringList;
  i, k, missing: Integer;
  line, fld: string;
  f: IInterface;
begin
  Result := 0;
  keys := TStringList.Create; fields := TStringList.Create; texts := TStringList.Create;
  used := TStringList.Create; sigs := TStringList.Create;
  nChanged := 0; nSame := 0; nMismatch := 0;
  if not FileExists(ScriptsPath + LIST_NAME) then begin
    AddMessage('ERROR: ' + ScriptsPath + LIST_NAME + ' not found.');
    Exit;
  end;
  raw := TStringList.Create;
  raw.LoadFromFile(ScriptsPath + LIST_NAME);
  for i := 1 to raw.Count - 1 do begin
    line := raw[i];
    if Trim(line) <> '' then begin
      keys.Add(LowerCase(Field(line, 2) + ':' + Field(line, 1) + ':' + Field(line, 3)));
      fld := Field(line, 4);
      if UpperCase(fld) = 'RNAM' then fld := 'rnam';
      fields.Add(fld);
      texts.Add(StringReplace(Field(line, 5), '\\', '\', [rfReplaceAll]));
      used.Add('0');
      if sigs.IndexOf(UpperCase(Field(line, 1))) < 0 then sigs.Add(UpperCase(Field(line, 1)));
    end;
  end;
  raw.Free;
  AddMessage(IntToStr(keys.Count) + ' text edits in the list.');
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
    if GetFileName(f) <> PATCH_NAME then
      for k := 0 to sigs.Count - 1 do ScanGroup(f, sigs[k]);
  end;
  missing := 0;
  for i := 0 to used.Count - 1 do
    if used[i] = '0' then begin
      missing := missing + 1;
      AddMessage('NOT FOUND: ' + keys[i]);
    end;
  AddMessage('Changed: ' + IntToStr(nChanged) + '. Already done: ' + IntToStr(nSame) +
             '. Field mismatch: ' + IntToStr(nMismatch) + '. Records not found: ' + IntToStr(missing) + '.');
  AddMessage('Nothing is saved until you close FO4Edit and tick ' + PATCH_NAME + '.');
  keys.Free; fields.Free; texts.Free; used.Free; sigs.Free;
end;

end.
