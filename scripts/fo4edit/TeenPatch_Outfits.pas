{
  Teen Patch - swap revealing clothing for modest vanilla clothing (DRAFT, test on the PC).

  Reads "teen-patch-outfits.txt", one swap per line:
      form:<plugin>:<id of the revealing item> => form:<plugin>:<id of the modest item>
  (both ARMO records already in the game; chosen from the image review).
  For every record that hands the revealing item out - outfits (OTFT), leveled lists
  (LVLI), characters (NPC_), containers (CONT) and copies placed in the world (REFR) -
  it copies the winning version into TeenPatch.esp and points each of those entries at
  the modest item instead. The revealing item itself isn't deleted or changed, so
  turning the patch off brings everything back. Writes ONLY to TeenPatch.esp.

  Messages show ids and counts only.
}
unit userscript;

const
  PATCH_NAME = 'TeenPatch.esp';
  LIST_NAME  = 'teen-patch-outfits.txt';

var
  srcKeys, dstKeys: TStringList;
  patch: IInterface;
  nRecords, nLinks, nBad: Integer;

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

function KeyOf(r: IInterface): string;
begin
  Result := LowerCase('form:' + GetFileName(GetFile(MasterOrSelf(r))) + ':' + IntToHex(FormID(r) and $00FFFFFF, 6));
end;

{ Find a record from "form:<plugin>:<id>" by scanning that plugin's ARMO group. }
function FindArmo(key: string): IInterface;
var
  i, j: Integer;
  f, g, r: IInterface;
begin
  Result := nil;
  for i := 0 to FileCount - 1 do begin
    f := FileByIndex(i);
    g := GroupBySignature(f, 'ARMO');
    if Assigned(g) then
      for j := 0 to ElementCount(g) - 1 do begin
        r := ElementByIndex(g, j);
        if IsMaster(r) and (KeyOf(r) = key) then begin
          Result := r;
          Exit;
        end;
      end;
  end;
end;

{ Point every element under e that links to src at dst. Returns how many changed. }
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

procedure Swap(src, dst: IInterface);
var
  i, n: Integer;
  user, w, o: IInterface;
  s: string;
begin
  for i := ReferencedByCount(src) - 1 downto 0 do begin
    user := ReferencedByIndex(src, i);
    s := Signature(user);
    if ((s = 'OTFT') or (s = 'LVLI') or (s = 'NPC_') or (s = 'CONT') or (s = 'REFR')) and IsMaster(user) then begin
      w := WinningOverride(user);
      if GetFileName(GetFile(w)) = GetFileName(patch) then
        o := w
      else begin
        AddRequiredElementMasters(w, patch, False);
        AddRequiredElementMasters(dst, patch, False);
        o := wbCopyElementToFile(w, patch, False, True);
      end;
      n := Repoint(o, src, dst);
      if n > 0 then begin
        nRecords := nRecords + 1;
        nLinks := nLinks + n;
      end;
    end;
  end;
end;

function Initialize: Integer;
var
  i, p: Integer;
  raw: TStringList;
  line: string;
  src, dst: IInterface;
begin
  Result := 0;
  srcKeys := TStringList.Create;
  dstKeys := TStringList.Create;
  nRecords := 0; nLinks := 0; nBad := 0;
  if not FileExists(ScriptsPath + LIST_NAME) then begin
    AddMessage('ERROR: ' + ScriptsPath + LIST_NAME + ' not found.');
    Exit;
  end;
  raw := TStringList.Create;
  raw.LoadFromFile(ScriptsPath + LIST_NAME);
  for i := 0 to raw.Count - 1 do begin
    line := LowerCase(Trim(raw[i]));
    p := Pos('=>', line);
    if (Copy(line, 1, 5) = 'form:') and (p > 0) then begin
      srcKeys.Add(Trim(Copy(line, 1, p - 1)));
      dstKeys.Add(Trim(Copy(line, p + 2, Length(line))));
    end;
  end;
  raw.Free;
  if srcKeys.Count = 0 then begin
    AddMessage('The list has no swaps yet (fill it from the image review).');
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
  for i := 0 to srcKeys.Count - 1 do begin
    src := FindArmo(srcKeys[i]);
    dst := FindArmo(dstKeys[i]);
    if not Assigned(src) or not Assigned(dst) then begin
      nBad := nBad + 1;
      AddMessage('NOT FOUND (both must be clothing/armor records): ' + srcKeys[i] + ' => ' + dstKeys[i]);
    end else
      Swap(src, dst);
  end;
  AddMessage('Records changed: ' + IntToStr(nRecords) + '. Entries swapped: ' + IntToStr(nLinks) +
             '. Swaps not found: ' + IntToStr(nBad) + '.');
  AddMessage('Nothing is saved until you close FO4Edit and tick ' + PATCH_NAME + '.');
  srcKeys.Free;
  dstKeys.Free;
end;

end.
