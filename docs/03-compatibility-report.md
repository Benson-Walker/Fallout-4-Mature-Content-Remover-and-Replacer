# 3. Compatibility report

Status: **empty**. Filled in at Gate 3 (per mod, from its review) and after each
install stage (LOOT and FO4Edit).

## 3.1 Version requirements

| Id | Mod | Needs game version | Our version | OK? | Evidence |
|---|---|---|---|---|---|

## 3.2 Dependency graph

Each mod → what it needs (masters, frameworks, DLC). And the reverse: what needs it.
Removing anything is checked against the reverse list first.

| Id | Mod | Requires | Required by |
|---|---|---|---|

## 3.3 Known issues (from the mods' pages)

| Id | Mod | Issue | Source (posts/bugs/changelog) | Affects us? | Mitigation |
|---|---|---|---|---|---|

## 3.4 Plugin conflicts (FO4Edit)

Per stage: load the whole profile in FO4Edit, *Apply Filter for Cleaning* /
conflict filter, and list every record where two or more of our mods disagree
(red/orange). Each gets a decision: winner OK / patch needed / reorder.

| Stage | Record (FormID / EditorID) | Type | Mods involved | Winner | Correct? | Action |
|---|---|---|---|---|---|---|

## 3.5 File conflicts (MO2)

Loose-file and archive overwrites between mods (MO2 *Conflicts* tab).

| Stage | File | Winning mod | Losing mod(s) | Intended? |
|---|---|---|---|---|

## 3.6 LOOT messages

**No warning is silently ignored.** Each one is listed with what was done about it.

| Stage | Plugin | Message | Severity | Action / reason accepted |
|---|---|---|---|---|

## 3.7 Coverage gaps

Audit areas (`04-content-audit-checklist.md`) that no approved mod covers.

| Audit area | Base / DLC | Gap | Options |
|---|---|---|---|
