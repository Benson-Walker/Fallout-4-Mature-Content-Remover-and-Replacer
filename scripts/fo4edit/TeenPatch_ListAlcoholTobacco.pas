{
  Teen Patch - step 1: list every alcohol and tobacco item (READ-ONLY).

  Changes nothing. Writes "TeenPatch_alcohol_tobacco.csv" next to this script
  (FO4Edit's "Edit Scripts" folder) and prints the same lines in FO4Edit's
  Messages tab.

  Finds:
    ALCH (food/drink/chems) with the ObjectTypeAlcohol keyword, or whose name
         looks like a drink on the rename list
    MISC (junk) whose name looks like tobacco or an ashtray

  Each line: kind, plugin, local id, editor id, name, winning plugin.
  "plugin:localid" is the stable key the rename list can use (form:...).

  Run it: load the whole Teen profile in FO4Edit, right-click any plugin >
  Apply Script > TeenPatch_ListAlcoholTobacco.
}
unit userscript;

const
  OUT_NAME = 'TeenPatch_alcohol_tobacco.csv';

var
  sl: TStringList;

function HasKeywordEdid(e: IInterface; kw: string): Boolean;
var
  kwda, k: IInterface;
  i: Integer;
begin
  Result := False;
  kwda := ElementBySignature(e, 'KWDA');
  if not Assigned(kwda) then Exit;
  for i := 0 to ElementCount(kwda) - 1 do begin
    k := LinksTo(ElementByIndex(kwda, i));
    if Assigned(k) then
      if LowerCase(EditorID(k)) = LowerCase(kw) then begin
        Result := True;
        Exit;
      end;
  end;
end;

{ True if the name contains any of the '|'-separated words (case-insensitive). }
function NameHas(name, words: string): Boolean;
var
  rest, w, low: string;
  p: Integer;
begin
  Result := False;
  low := LowerCase(name);
  rest := words + '|';
  while rest <> '' do begin
    p := Pos('|', rest);
    w := Copy(rest, 1, p - 1);
    rest := Copy(rest, p + 1, Length(rest));
    if (w <> '') and (Pos(w, low) > 0) then begin
      Result := True;
      Exit;
    end;
  end;
end;

function Csv(s: string): string;
begin
  Result := '"' + StringReplace(s, '"', '""', [rfReplaceAll]) + '"';
end;

procedure Report(kind: string; r: IInterface);
var
  w: IInterface;
  line: string;
begin
  w := WinningOverride(r);
  line := Csv(kind) + ',' +
          Csv(GetFileName(GetFile(r))) + ',' +
          Csv(IntToHex(FormID(r) and $00FFFFFF, 6)) + ',' +
          Csv(EditorID(r)) + ',' +
          Csv(GetElementEditValues(r, 'FULL')) + ',' +
          Csv(GetFileName(GetFile(w)));
  sl.Add(line);
  AddMessage(line);
end;

procedure ScanGroup(f: IInterface; sig: string);
var
  g, r: IInterface;
  i: Integer;
  name: string;
begin
  g := GroupBySignature(f, sig);
  if not Assigned(g) then Exit;
  for i := 0 to ElementCount(g) - 1 do begin
    r := ElementByIndex(g, i);
    if IsMaster(r) then begin
      name := GetElementEditValues(r, 'FULL');
      if sig = 'ALCH' then begin
        if HasKeywordEdid(WinningOverride(r), 'ObjectTypeAlcohol') or
           NameHas(name, 'beer|gwinnett|whiskey|bourbon|vodka|wine|rum|moonshine|wastelander|nuka-cola dark') then
          Report('drink', r);
      end else begin
        if NameHas(name, 'cigar|smok|tobacco|ashtray') then
          Report('tobacco', r);
      end;
    end;
  end;
end;

function Initialize: Integer;
var
  i: Integer;
  f: IInterface;
begin
  sl := TStringList.Create;
  sl.Add('kind,plugin,local_id,editor_id,name,winning_plugin');
  for i := 0 to FileCount - 1 do begin
    f := FileByIndex(i);
    ScanGroup(f, 'ALCH');
    ScanGroup(f, 'MISC');
  end;
  sl.SaveToFile(ScriptsPath + OUT_NAME);
  AddMessage(IntToStr(sl.Count - 1) + ' items listed. Saved to ' + ScriptsPath + OUT_NAME);
  sl.Free;
  Result := 0;
end;

end.
