# file-organizer

Sorts a messy folder into subfolders by file type or by date, and can undo the
whole run afterwards. It never deletes anything and never overwrites a file.

Standard library only.

## Run it

```bash
python3 -m organizer ~/Downloads            # show the plan, change nothing
python3 -m organizer ~/Downloads --apply    # move the files
python3 -m organizer ~/Downloads --undo     # put them all back
```

A dry run looks like this:

```
Would move 5 file(s) in /tmp/demo_dl:
  clients.xlsx  ->  spreadsheets/clients.xlsx
  invoice.pdf  ->  documents/invoice.pdf
  main.py  ->  code/main.py
  notes.txt  ->  documents/notes.txt
  photo.jpg  ->  images/photo.jpg

This was a dry run. Add --apply to actually move the files.
```

By date instead of type:

```bash
python3 -m organizer ~/Downloads --by date    # 2026/03/photo.jpg
```

## Why it is safe to run

- **Dry run by default.** Nothing moves until you add `--apply`.
- **Nothing is deleted or overwritten.** If a name is taken, the new file becomes
  `report (2).pdf`.
- **Only the files directly inside the folder are moved.** Existing folders are
  left alone, so running it twice does nothing the second time.
- **Hidden files stay put** unless you pass `--include-hidden`.
- **Undo is real.** Each run writes `.organizer-manifest.json` in the folder, and
  `--undo` moves every file back and removes the folders the run created (only if
  they are empty).

## Tests

```bash
python3 -m unittest discover -s tests -v
```

23 tests: classification, the plan (dry runs, hidden files, name collisions,
date folders), the move, the manifest, the undo (including a folder that has
since received a new file), and the command line.

## How it is built

| File | What is in it |
| --- | --- |
| `organizer/plan.py` | decides where each file goes, and prints the plan |
| `organizer/apply.py` | moves the files, writes the manifest, and undoes it |
| `organizer/cli.py` | the command line |

Planning is separate from moving on purpose: a plan can be printed, read, and
tested without touching a single file.

## Ideas for next steps

- a `--rules my-rules.json` file so a client can rename categories
- sorting by the date in the filename when it has one
- a `--older-than 30` option to only touch old files

---

## بالعربي

بيرتب فولدر مكركب: ملفات الصور في فولدر، الـ PDF في فولدر، وهكذا، أو حسب
تاريخ الملف. الافتراضي إنه بيوريك الخطة بس ومش بينقل حاجة، ولما تنقل تقدر
ترجع كل حاجة بضغطة واحدة بـ `--undo`. مفيش حذف ولا كتابة فوق ملف موجود.

```bash
python3 -m organizer ~/Downloads
python3 -m organizer ~/Downloads --apply
python3 -m organizer ~/Downloads --undo
```
