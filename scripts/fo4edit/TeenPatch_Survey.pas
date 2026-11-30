{
  Teen Patch - survey (READ-ONLY). Sizes every remaining job. Changes nothing.

  Writes into FO4Edit's "Edit Scripts" folder:
    TeenSurvey_summary.txt   COUNTS ONLY - spoiler-free, fine to read.
    TeenSurvey_gore_objects.csv, TeenSurvey_gore_refs.csv,
    TeenSurvey_outfits.csv, TeenSurvey_smoking.csv, TeenSurvey_perks.csv, TeenSurvey_skins.csv,
    TeenSurvey_flirt.csv
      DETAIL - names places and lines: move them to the project's
      spoilers/scans/ without opening them.

  What it measures:
    1. Gore/blood set dressing: candidate base objects (by editor id and model
       path), every placed copy, how many sit inside a precombined mesh (the
       hard ones), how many don't (safe to switch off), how many are already off.
    2. Outfits: every armor/clothing item used in an outfit, with how many
       outfits use it (the list to review for revealing ones).
    3. Smoking: idle animations, markers and furniture that look like smoking.
    4. Perks: Cannibal, Lover's Embrace, Bloody Mess, Party Boy/Girl.
    4b. Skins (what an unclothed body looks like) and their torso parts: adult,
       child, ghoul - for the white undergarments (decision 20).
    5. Dialogue: total lines and words (size of the read and the muting job),
       and player options whose prompt says "flirt".

  Needs FO4Edit's reference info (it builds it after loading; wait for
  "Background Loader: finished" before running). If every placed-copy count is
  0, it wasn't built yet: run again.

  Run it: load the whole Teen profile in FO4Edit, right-click any plugin >
  Apply Script > TeenPatch_Survey. It takes a few minutes.
}
unit userscript;

const
  GORE_WORDS  = 'gore|blood|meat|bodypart|gib|viscera|guts|entrail|corpse|severed|torso|limb|impale|skewer|hangingbody|deadbody';
  SMOKE_WORDS = 'smok|cigar|cigarette|tobacco';

var
  goreObj, goreRefs, outfits, smoking, perks, flirt, skins, members, summary: TStringList;
  scannedCells, precombined, armoKeys, armoCounts: TStringList;
  nGoreObj, nGoreRefs, nInPre, nNotPre, nAlreadyOff: Integer;
  nInfo, nLines, nWords, nFlirt, nSmoke, nPerk, nSkin: Integer;

{ ---------- helpers ---------- }

function Csv(s: string): string;
begin
  Result := '"' + StringReplace(s, '"', '""', [rfReplaceAll]) + '"';
end;

function LocalId(e: IInterface): string;
begin
  Result := GetFileName(GetFile(MasterOrSelf(e))) + ':' + IntToHex(FormID(e) and $00FFFFFF, 6);
end;

{ True if s contains any of the '|'-separated words (case-insensitive). }
function HasAny(s, words: string): Boolean;
var
  rest, w, low: string;
  p: Integer;
begin
  Result := False;
  low := LowerCase(s);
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

function YesNo(b: Boolean): string;
begin
  if b then Result := 'yes' else Result := 'no';
end;

{ True if the record carries the Teen Patch's never-true condition (GetRandomPercent == -1). }
function HasNeverTrue(r: IInterface): Boolean;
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

{ Editor ids of the armor addons a skin/armor uses, joined with | }
function AddonEdids(r: IInterface): string;
var
  models, l: IInterface;
  i: Integer;
begin
  Result := '';
  models := ElementByName(r, 'Models');
  if not Assigned(models) then Exit;
  for i := 0 to ElementCount(models) - 1 do begin
    l := LinksTo(ElementByPath(ElementByIndex(models, i), 'MODL'));
    if not Assigned(l) then l := LinksTo(ElementByIndex(ElementByIndex(models, i), 0));
    if Assigned(l) then begin
      if Result <> '' then Result := Result + '|';
      Result := Result + EditorID(l);
    end;
  end;
end;

{ key=value facts the verifier reads, by record type }
function Extra(sig: string; w: IInterface): string;
begin
  Result := '';
  if (sig = 'IDLE') or (sig = 'PERK') then Result := 'blocked=' + YesNo(HasNeverTrue(w));
  if sig = 'PERK' then
    Result := Result + ';effects=' + IntToStr(ElementCount(ElementByName(w, 'Effects'))) +
              ';level=' + GetElementEditValues(w, 'DATA\Level') +
              ';clip=' + GetElementEditValues(w, 'FNAM');
  if sig = 'ARMO' then Result := 'addons=' + AddonEdids(w);
end;

function WordCount(s: string): Integer;
var
  i: Integer;
  inWord: Boolean;
begin
  Result := 0;
  inWord := False;
  for i := 1 to Length(s) do
    if (s[i] = ' ') or (s[i] = #9) or (s[i] = #10) or (s[i] = #13) then
      inWord := False
    else if not inWord then begin
      inWord := True;
      Result := Result + 1;
    end;
end;

{ Every REFR that any sub-element of e links to goes into the precombined set. }
{ Every placed object in a cell's merged meshes goes into the precombined set, and one row
  per object into TeenSurvey_precombined_members.csv: what's in that cell's merged scenery
  and which model it uses (scripts/gore/precombine_blank.py proves a shared material is used
  only by gore there before touching it). }
procedure CollectRefLinks(e: IInterface; cellId: string);
var
  i: Integer;
  c, l, base: IInterface;
begin
  for i := 0 to ElementCount(e) - 1 do begin
    c := ElementByIndex(e, i);
    l := LinksTo(c);
    if Assigned(l) then
      if Signature(l) = 'REFR' then
        if precombined.IndexOf(IntToHex(FormID(l), 8)) < 0 then begin
          precombined.Add(IntToHex(FormID(l), 8));
          base := LinksTo(ElementBySignature(l, 'NAME'));
          if Assigned(base) then begin
            base := WinningOverride(base);
            members.Add(Csv(cellId) + ',' + Csv(LocalId(l)) + ',' + Csv(Signature(base)) + ',' +
                        Csv(EditorID(base)) + ',' + Csv(GetElementEditValues(base, 'Model\MODL')));
          end;
        end;
    CollectRefLinks(c, cellId);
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
    if Assigned(x) then CollectRefLinks(x, LocalId(cell));
  end;
  Result := precombined.IndexOf(IntToHex(FormID(ref), 8)) >= 0;
end;

{ ---------- 1. gore ---------- }

procedure SurveyGoreObject(obj: IInterface);
var
  i, nRefs, nPre, nOff: Integer;
  r, w: IInterface;
  pre: Boolean;
begin
  nRefs := 0; nPre := 0; nOff := 0;
  for i := 0 to ReferencedByCount(obj) - 1 do begin
    r := ReferencedByIndex(obj, i);
    if (Signature(r) = 'REFR') and IsMaster(r) then
      if FormID(LinksTo(ElementBySignature(r, 'NAME'))) = FormID(obj) then begin
        w := WinningOverride(r);
        nRefs := nRefs + 1;
        pre := InPrecombine(r);
        if pre then nPre := nPre + 1;
        if GetIsInitiallyDisabled(w) then nOff := nOff + 1;
        goreRefs.Add(Csv(LocalId(r)) + ',' + Csv(EditorID(obj)) + ',' +
                     Csv(Name(LinksTo(ElementByName(r, 'Cell')))) + ',' +
                     Csv(LocalId(LinksTo(ElementByName(r, 'Cell')))) + ',' +
                     YesNo(pre) + ',' + YesNo(GetIsInitiallyDisabled(w)));
      end;
  end;
  nGoreObj := nGoreObj + 1;
  nGoreRefs := nGoreRefs + nRefs;
  nInPre := nInPre + nPre;
  nNotPre := nNotPre + (nRefs - nPre);
  nAlreadyOff := nAlreadyOff + nOff;
  goreObj.Add(Csv(Signature(obj)) + ',' + Csv(LocalId(obj)) + ',' + Csv(EditorID(obj)) + ',' +
              Csv(GetElementEditValues(obj, 'Model\MODL')) + ',' +
              IntToStr(nRefs) + ',' + IntToStr(nPre) + ',' + IntToStr(nRefs - nPre) + ',' + IntToStr(nOff));
end;

procedure ScanGore(f: IInterface; sig: string);
var
  g, r, w: IInterface;
  i: Integer;
  ed, model: string;
begin
  g := GroupBySignature(f, sig);
  if not Assigned(g) then Exit;
  for i := 0 to ElementCount(g) - 1 do begin
    r := ElementByIndex(g, i);
    if IsMaster(r) then begin
      w := WinningOverride(r);
      ed := EditorID(w);
      model := GetElementEditValues(w, 'Model\MODL');
      if HasAny(ed, GORE_WORDS) or HasAny(model, GORE_WORDS) then
        SurveyGoreObject(r);
    end;
  end;
end;

{ ---------- 2. outfits ---------- }

procedure ScanOutfits(f: IInterface);
var
  g, o, items, it, l: IInterface;
  i, j, k: Integer;
  key: string;
begin
  g := GroupBySignature(f, 'OTFT');
  if not Assigned(g) then Exit;
  for i := 0 to ElementCount(g) - 1 do begin
    o := ElementByIndex(g, i);
    if IsMaster(o) then begin
      items := ElementBySignature(WinningOverride(o), 'INAM');
      if Assigned(items) then
        for j := 0 to ElementCount(items) - 1 do begin
          it := ElementByIndex(items, j);
          l := LinksTo(it);
          if Assigned(l) then begin
            key := Signature(l) + '|' + LocalId(l) + '|' + EditorID(l) + '|' +
                   GetElementEditValues(WinningOverride(l), 'FULL');
            k := armoKeys.IndexOf(key);
            if k < 0 then begin
              armoKeys.Add(key);
              armoCounts.Add('1');
            end else
              armoCounts[k] := IntToStr(StrToInt(armoCounts[k]) + 1);
          end;
        end;
    end;
  end;
end;

{ ---------- 3. smoking, 4. perks ---------- }

function ScanByName(f: IInterface; sig, words: string; list: TStringList): Integer;
var
  g, r, w: IInterface;
  i: Integer;
begin
  Result := 0;
  g := GroupBySignature(f, sig);
  if not Assigned(g) then Exit;
  for i := 0 to ElementCount(g) - 1 do begin
    r := ElementByIndex(g, i);
    if IsMaster(r) then begin
      w := WinningOverride(r);
      if HasAny(EditorID(w), words) or HasAny(GetElementEditValues(w, 'FULL'), words) then begin
        Result := Result + 1;
        list.Add(Csv(sig) + ',' + Csv(LocalId(r)) + ',' + Csv(EditorID(w)) + ',' +
                 Csv(GetElementEditValues(w, 'FULL')) + ',' + IntToStr(ReferencedByCount(r)) + ',' +
                 Csv(Extra(sig, w)));
      end;
    end;
  end;
end;

{ ---------- 5. dialogue ---------- }

procedure ScanDialogue(f: IInterface);
var
  g, d, cg, info, w, resp: IInterface;
  i, j, k: Integer;
  prompt, txt: string;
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
            w := WinningOverride(info);
            nInfo := nInfo + 1;
            resp := ElementByName(w, 'Responses');
            if Assigned(resp) then
              for k := 0 to ElementCount(resp) - 1 do begin
                txt := GetElementEditValues(ElementByIndex(resp, k), 'NAM1');
                if txt <> '' then begin
                  nLines := nLines + 1;
                  nWords := nWords + WordCount(txt);
                end;
              end;
            prompt := GetElementEditValues(w, 'RNAM');
            if Pos('flirt', LowerCase(prompt)) > 0 then begin
              nFlirt := nFlirt + 1;
              flirt.Add(Csv(LocalId(info)) + ',' + Csv(EditorID(d)) + ',' + Csv(prompt) + ',' + YesNo(HasNeverTrue(w)));
            end;
          end;
        end;
    end;
  end;
end;

{ ---------- main ---------- }

procedure Save(list: TStringList; name: string);
begin
  list.SaveToFile(ScriptsPath + name);
end;

function Initialize: Integer;
var
  i: Integer;
  f: IInterface;
begin
  goreObj := TStringList.Create;   goreObj.Add('sig,id,editor_id,model,placed,in_precombine,not_in_precombine,already_off');
  goreRefs := TStringList.Create;  goreRefs.Add('ref_id,base_editor_id,cell,cell_id,in_precombine,already_off');
  members := TStringList.Create;   members.Add('cell_id,ref_id,base_sig,base_editor_id,model');
  outfits := TStringList.Create;   outfits.Add('sig,id,editor_id,name,used_in_outfits');
  smoking := TStringList.Create;   smoking.Add('sig,id,editor_id,name,referenced_by,extra');
  perks := TStringList.Create;     perks.Add('sig,id,editor_id,name,referenced_by,extra');
  flirt := TStringList.Create;     flirt.Add('info_id,topic_editor_id,prompt,blocked');
  skins := TStringList.Create;     skins.Add('sig,id,editor_id,name,referenced_by,extra');
  summary := TStringList.Create;
  scannedCells := TStringList.Create; scannedCells.Sorted := True;
  precombined := TStringList.Create;  precombined.Sorted := True;
  armoKeys := TStringList.Create;
  armoCounts := TStringList.Create;

  for i := 0 to FileCount - 1 do begin
    f := FileByIndex(i);
    AddMessage('Surveying ' + GetFileName(f) + ' ...');
    ScanGore(f, 'STAT'); ScanGore(f, 'MSTT'); ScanGore(f, 'SCOL');
    ScanGore(f, 'FURN'); ScanGore(f, 'TXST'); ScanGore(f, 'PKIN');
    ScanGore(f, 'CONT');   { gore containers: they may hold loot, so they get a new look, not switched off }
    ScanOutfits(f);
    nSmoke := nSmoke + ScanByName(f, 'IDLE', SMOKE_WORDS, smoking);
    nSmoke := nSmoke + ScanByName(f, 'IDLM', SMOKE_WORDS, smoking);
    nSmoke := nSmoke + ScanByName(f, 'FURN', SMOKE_WORDS, smoking);
    nPerk := nPerk + ScanByName(f, 'PERK', 'cannibal|lover|bloody mess|bloodymess|party boy|party girl|partyboy|partygirl|better critical|bettercritical|critical banker|criticalbanker|penetrator', perks);
    nSkin := nSkin + ScanByName(f, 'ARMO', 'skinnaked|skin naked|nakedskin|skinchild|skinghoul', skins);
    nSkin := nSkin + ScanByName(f, 'ARMA', 'nakedtorso|naked torso|nakedbody|childbody|ghoulbody', skins);
    ScanDialogue(f);
  end;

  for i := 0 to armoKeys.Count - 1 do
    outfits.Add(Csv(StringReplace(armoKeys[i], '|', '","', [rfReplaceAll])) + ',' + armoCounts[i]);

  summary.Add('Teen Patch survey - counts only (spoiler-free)');
  summary.Add('');
  summary.Add('GORE / BLOOD SET DRESSING');
  summary.Add('  Candidate base objects:            ' + IntToStr(nGoreObj));
  summary.Add('  Placed copies in the world:        ' + IntToStr(nGoreRefs));
  summary.Add('    inside precombined meshes (hard): ' + IntToStr(nInPre));
  summary.Add('    not precombined (easy to hide):  ' + IntToStr(nNotPre));
  summary.Add('    already switched off:            ' + IntToStr(nAlreadyOff));
  summary.Add('');
  summary.Add('OUTFITS');
  summary.Add('  Items worn in outfits (to review): ' + IntToStr(armoKeys.Count));
  summary.Add('');
  summary.Add('SMOKING');
  summary.Add('  Animations / markers / furniture:  ' + IntToStr(nSmoke));
  summary.Add('');
  summary.Add('UNCLOTHED-BODY SKINS AND THEIR TORSO PARTS: ' + IntToStr(nSkin));
  summary.Add('');
  summary.Add('PERKS FOUND (Cannibal, Lover''s Embrace, Bloody Mess, Party Boy/Girl): ' + IntToStr(nPerk));
  summary.Add('');
  summary.Add('DIALOGUE');
  summary.Add('  Dialogue entries:                  ' + IntToStr(nInfo));
  summary.Add('  Spoken/subtitled lines:            ' + IntToStr(nLines));
  summary.Add('  Words:                             ' + IntToStr(nWords));
  summary.Add('  Player options marked "flirt":     ' + IntToStr(nFlirt));
  if (nGoreObj > 0) and (nGoreRefs = 0) then begin
    summary.Add('');
    summary.Add('WARNING: no placed copies found at all - reference info was probably not built yet. Run again.');
  end;

  Save(summary, 'TeenSurvey_summary.txt');
  Save(goreObj, 'TeenSurvey_gore_objects.csv');
  Save(goreRefs, 'TeenSurvey_gore_refs.csv');
  Save(members, 'TeenSurvey_precombined_members.csv');
  Save(outfits, 'TeenSurvey_outfits.csv');
  Save(smoking, 'TeenSurvey_smoking.csv');
  Save(perks, 'TeenSurvey_perks.csv');
  Save(flirt, 'TeenSurvey_flirt.csv');
  Save(skins, 'TeenSurvey_skins.csv');
  for i := 0 to summary.Count - 1 do AddMessage(summary[i]);
  AddMessage('Detail files: move TeenSurvey_*.csv to spoilers/scans/ without opening them.');

  goreObj.Free; goreRefs.Free; members.Free; outfits.Free; smoking.Free; perks.Free; flirt.Free; skins.Free;
  summary.Free; scannedCells.Free; precombined.Free; armoKeys.Free; armoCounts.Free;
  Result := 0;
end;

end.
