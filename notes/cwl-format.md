# TeXstudio CWL Format Markers and Semantics

Source document: `utilities/manual/source/background.md` from the official TeXstudio repository (`texstudio-org/texstudio`).

## Documented Markers Handled

1. **`#include:<packagename>`**
   - Location: `utilities/manual/source/background.md:137`
   - Exact quote (<= 15 words): *"also load packagename.cwl. This should be used to indicate that a package depends on"*
   - Semantics: Declares a package dependency. Emitted as a `REQUIRES_DEP` edge from the enclosing package to `<packagename>`.

2. **`#ifOption:<option>`**
   - Location: `utilities/manual/source/background.md:164`
   - Exact quote (<= 15 words): *"the following block is only loaded if <option> was used in the usepackage command"*
   - Semantics: Opens a conditional block. In our graph parser, any command, environment, or dependency declared inside an `#ifOption` block is tagged with `condition` equal to the innermost enclosing option string.

3. **`#endif`**
   - Location: `utilities/manual/source/background.md:167`
   - Exact quote (<= 15 words): *"end conditional block"*
   - Semantics: Closes the innermost open `#ifOption` block on the option stack.

4. **`#keyvals:<command>`**
   - Location: `utilities/manual/source/background.md:143`
   - Exact quote (<= 15 words): *"start definition of keyvals for command, see graphicx.cwl in source code"*
   - Semantics: Begins a block of key-value option definitions. Lines inside `#keyvals`...`#endkeyvals` are package option values and are skipped from command extraction.

5. **`#endkeyvals`**
   - Location: `utilities/manual/source/background.md:162`
   - Exact quote (<= 15 words): *"end definition of keyvals, see graphicx.cwl in source code"*
   - Semantics: Closes the current `#keyvals` block.

6. **`#/env` (classification `/env1,env2,...`)**
   - Location: `utilities/manual/source/background.md:292`
   - Exact quote (<= 15 words): *"valid only in environment env1 or env2 etc."*
   - Semantics: Restricts command validity to the specified environment(s). Emitted as a `SCOPED_TO` edge from the command to each designated environment.

7. **`#*` (classification `*`)**
   - Location: `utilities/manual/source/background.md:265`
   - Exact quote (<= 15 words): *"unusual command which is used for completion only in with the 'all' tab"*
   - Semantics: Marker indicating an unusual command. Stripped from the signature during command name and argument schema extraction.

8. **`#S` (classification `S`)**
   - Location: `utilities/manual/source/background.md:266`
   - Exact quote (<= 15 words): *"do not show in completer at all. This marker may be followed by other"*
   - Semantics: Hidden from completer. Stripped from the signature during command name extraction.

9. **`#m` (classification `m`)**
   - Location: `utilities/manual/source/background.md:268`
   - Exact quote (<= 15 words): *"valid only in math environment"*
   - Semantics: Math-mode only classifier. Stripped during command signature parsing.

10. **`#r` (classification `r`)**
    - Location: `utilities/manual/source/background.md:272`
    - Exact quote (<= 15 words): *"this command declares a reference like '\ref{key}'"*
    - Semantics: Reference declaration classifier. Stripped during command signature parsing.

11. **`#c` (classification `c`)**
    - Location: `utilities/manual/source/background.md:273`
    - Exact quote (<= 15 words): *"this command declares a citation like '\cite{key}'"*
    - Semantics: Citation declaration classifier. Stripped during command signature parsing.

## Undocumented Markers

- **`#c` after `\usepackage/pkg#c`**: Although `#c` in command classification means citation, its usage as a suffix on `\usepackage/...#c` denotes "keyvals only used for completion, not for syntax checking" (`background.md:154`). When encountered on command lines outside keyvals, it is treated per classifier `c`.
- Any custom ad-hoc hash suffixes not defined in the classification table (e.g. internal parser flags) are treated as **UNDOCUMENTED** and not given ungrounded semantic interpretations.
