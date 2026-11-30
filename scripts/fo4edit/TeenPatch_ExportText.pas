{
  Teen Patch - export all player-visible text (READ-ONLY). Changes nothing.

  Writes TeenText_export_before.tsv or TeenText_export_after.tsv into FO4Edit's "Edit Scripts"
  folder. "TeenText_mode.txt" there (written by the build runner) says which: "before" =
  the text as it is WITHOUT TeenPatch.esp's changes (what the voice-mute plan must come
  from: muted lines still need their audio fixed even once their subtitles say "--");
  anything else = with them (what the build check reads). It is MATURE
  MATERIAL (every line of dialogue): move it to the project's spoilers/scans/
  without opening it. The scanner (scripts/textscan/textscan.py) reads it.

  Columns (tab-separated): kind, plugin, local_id, editor_id, context, response, text
    INFO    each spoken/subtitled response line: context = topic editor id,
            response = response number (with local_id it names the voice file)
    PROMPT  the short player-choice text on the dialogue wheel
    other   any text field of quests, terminals, books, holotapes, messages,
            loading screens, perks and the names of characters/items/places;
            context = <child positions>|<field name>, e.g. 3/0/1|BTXT - Text: the field's
            exact place in the record (used by TeenPatch_TextEdits)

  Run it: load the whole Teen profile in FO4Edit, right-click any plugin >
  Apply Script > TeenPatch_ExportText.
}
unit userscript;

const
  MODE_FILE = 'TeenText_mode.txt';     { "before" = ignore TeenPatch.esp's changes; anything else = after }
  PATCH_NAME = 'TeenPatch.esp';

var
  sl: TStringList;
  nRows: Integer;
  beforeMode: Boolean;

{ The version the game would use: the winning one, or - in "before" mode - the winning
  one if TeenPatch.esp didn't exist (the last override from any other plugin). }
function Source(r: IInterface): IInterface;
var
  m, o: IInterface;
  i: Integer;
begin
  Result := WinningOverride(r);
  if not beforeMode then Exit;
  if LowerCase(GetFileName(GetFile(Result))) <> LowerCase(PATCH_NAME) then Exit;
  m := MasterOrSelf(r);
  Result := m;
  for i := 0 to OverrideCount(m) - 1 do begin
    o := OverrideByIndex(m, i);
    if LowerCase(GetFileName(GetFile(o))) <> LowerCase(PATCH_NAME) then Result := o;
  end;
end;

function Clean(s: string): string;
begin
  Result := StringReplace(s, #9, ' ', [rfReplaceAll]);
  Result := StringReplace(Result, #13#10, ' / ', [rfReplaceAll]);
  Result := StringReplace(Result, #10, ' / ', [rfReplaceAll]);
  Result := StringReplace(Result, #13, ' / ', [rfReplaceAll]);
end;

function LocalId(e: IInterface): string;
begin
  Result := IntToHex(FormID(e) and $00FFFFFF, 6);
end;

procedure Row(kind, plugin, id, edid, context, response, text: string);
begin
  if Trim(text) = '' then Exit;
  sl.Add(kind + #9 + plugin + #9 + id + #9 + Clean(edid) + #9 + Clean(context) + #9 + response + #9 + Clean(text));
  nRows := nRows + 1;
end;

function HasLetter(s: string): Boolean;
var
  i: Integer;
begin
  Result := False;
  for i := 1 to Length(s) do
    if ((s[i] >= 'A') and (s[i] <= 'Z')) or ((s[i] >= 'a') and (s[i] <= 'z')) then begin
      Result := True;
      Exit;
    end;
end;

function LooksLikeText(e: IInterface; v: string): Boolean;
var
  n, low: string;
begin
  Result := False;
  if Assigned(LinksTo(e)) then Exit;
  if not HasLetter(v) then Exit;
  n := Name(e);
  if Copy(n, 1, 4) = 'EDID' then Exit;
  low := LowerCase(v);
  if (Pos('.nif', low) > 0) or (Pos('.dds', low) > 0) or (Pos('.bgsm', low) > 0) or
     (Pos('.hkx', low) > 0) or (Pos('.wav', low) > 0) or (Pos('.swf', low) > 0) then Exit;
  { Only real text fields: names, descriptions, terminal/book/message text, prompts. }
  if (Copy(n, 1, 4) = 'FULL') or (Copy(n, 1, 4) = 'DESC') or (Copy(n, 1, 4) = 'NNAM') or
     (Copy(n, 1, 4) = 'ITXT') or (Copy(n, 1, 4) = 'BTXT') or (Copy(n, 1, 4) = 'RNAM') or
     (Copy(n, 1, 4) = 'CNAM') or (Copy(n, 1, 4) = 'TNAM') or (Copy(n, 1, 4) = 'SHRT') or
     (Copy(n, 1, 4) = 'UNAM') then
    Result := True;
end;

{ prefix = the chain of child positions from the record down to e, e.g. 3/0/1 }
procedure WalkText(rec, e: IInterface; prefix: string);
var
  i: Integer;
  c: IInterface;
  v, here: string;
begin
  for i := 0 to ElementCount(e) - 1 do begin
    c := ElementByIndex(e, i);
    if prefix = '' then here := IntToStr(i) else here := prefix + '/' + IntToStr(i);
    if ElementCount(c) > 0 then
      WalkText(rec, c, here)
    else begin
      v := GetEditValue(c);
      if LooksLikeText(c, v) then
        Row(Signature(rec), GetFileName(GetFile(MasterOrSelf(rec))), LocalId(rec), EditorID(rec),
            here + '|' + Name(c), '', v);
    end;
  end;
end;

procedure ExportGroup(f: IInterface; sig: string);
var
  g, r: IInterface;
  i: Integer;
begin
  g := GroupBySignature(f, sig);
  if not Assigned(g) then Exit;
  for i := 0 to ElementCount(g) - 1 do begin
    r := ElementByIndex(g, i);
    if (Signature(r) = sig) and IsMaster(r) then
      WalkText(r, Source(r), '');
  end;
end;

procedure ExportDialogue(f: IInterface);
var
  g, d, cg, info, w, resp, one: IInterface;
  i, j, k: Integer;
  plugin, num: string;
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
          if (Signature(info) = 'INFO') and IsMaster(info) then begin
            w := Source(info);
            plugin := GetFileName(GetFile(info));
            resp := ElementByName(w, 'Responses');
            if Assigned(resp) then
              for k := 0 to ElementCount(resp) - 1 do begin
                one := ElementByIndex(resp, k);
                num := GetElementEditValues(one, 'TRDA\Response number');
                if num = '' then num := IntToStr(k + 1);
                Row('INFO', plugin, LocalId(info), EditorID(d), EditorID(d), num,
                    GetElementEditValues(one, 'NAM1'));
              end;
            Row('PROMPT', plugin, LocalId(info), EditorID(d), EditorID(d), '',
                GetElementEditValues(w, 'RNAM'));
          end;
        end;
    end;
  end;
end;

function Initialize: Integer;
var
  i: Integer;
  f: IInterface;
  mode: TStringList;
  outName: string;
begin
  beforeMode := False;
  if FileExists(ScriptsPath + MODE_FILE) then begin
    mode := TStringList.Create;
    mode.LoadFromFile(ScriptsPath + MODE_FILE);
    if mode.Count > 0 then beforeMode := LowerCase(Trim(mode[0])) = 'before';
    mode.Free;
  end;
  if beforeMode then outName := 'TeenText_export_before.tsv' else outName := 'TeenText_export_after.tsv';
  AddMessage('Export mode: ' + outName);
  sl := TStringList.Create;
  sl.Add('kind' + #9 + 'plugin' + #9 + 'local_id' + #9 + 'editor_id' + #9 + 'context' + #9 + 'response' + #9 + 'text');
  nRows := 0;
  for i := 0 to FileCount - 1 do begin
    f := FileByIndex(i);
    AddMessage('Exporting text from ' + GetFileName(f) + ' ...');
    ExportDialogue(f);
    ExportGroup(f, 'QUST'); ExportGroup(f, 'TERM'); ExportGroup(f, 'BOOK');
    ExportGroup(f, 'NOTE'); ExportGroup(f, 'MESG'); ExportGroup(f, 'LSCR');
    ExportGroup(f, 'PERK'); ExportGroup(f, 'NPC_'); ExportGroup(f, 'WEAP');
    ExportGroup(f, 'ARMO'); ExportGroup(f, 'MISC'); ExportGroup(f, 'ALCH');
    ExportGroup(f, 'ACTI'); ExportGroup(f, 'CONT'); ExportGroup(f, 'FURN');
    ExportGroup(f, 'KEYM'); ExportGroup(f, 'AMMO'); ExportGroup(f, 'MGEF');
    ExportGroup(f, 'SPEL'); ExportGroup(f, 'FLOR');
  end;
  sl.SaveToFile(ScriptsPath + outName);
  AddMessage(IntToStr(nRows) + ' text entries exported to ' + ScriptsPath + outName);
  AddMessage('Mature material: move it to spoilers/scans/ without opening it.');
  sl.Free;
  Result := 0;
end;

end.
