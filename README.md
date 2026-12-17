# dusky
Where did all my disk space go? dusky answers by measuring a folder in the background and ranking its subfolders by size, each with a percent bar.

```
python3 app.py
```

## At a glance

- Pick any folder; the scan runs in a worker thread and the window never freezes.
- A tree lists subfolders, biggest first, with human-readable sizes (KB, MB, GB, TB).
- Each row has a bar showing its share of the folder you are currently viewing.
- Double-click a folder to make it the new top of the view; the percentages are recalculated.
- A second list shows the 20 largest files inside whatever you are viewing.
- Read-only. dusky never deletes, moves or renames anything.

## Getting it

From a checkout, run `python3 app.py`. From a release, download `dusky.pyz` off the Releases page and run `python3 dusky.pyz`.

Python 3.8 or newer is needed, plus Tk. Debian and Ubuntu package Tk separately (`sudo apt install python3-tk`); the standard installers for macOS and Windows include it. Nothing is downloaded at runtime, and the standard library is all it uses.

## Reading the screen

The upper tree is the folder breakdown. The first column is the folder name, the second its total size including everything below it, and the third a bar of block characters plus a number. A row reading `Videos  42.3 GB  ████████████████ 81.2%` means that folder holds four fifths of everything in the current view.

Click the arrow beside a folder to open it in place and see its own children; those rows are still measured against the view's top, so you can spot a single hungry grandchild without losing context. Double-click instead when you want to treat that folder as the new top, which makes the percentages relative to it.

The lower list names the biggest individual files. Its header says what it covers; as you drill down it narrows to the current folder. It is capped at 20 rows.

The status text beside the buttons shows scan progress while working and then the path and total size.

## Navigation and keys

| Control | Action |
|---------|--------|
| Choose folder button, Ctrl+O | Pick a folder and scan it |
| Up button, Backspace | Go back to the parent of the current view |
| Rescan button, F5 | Measure the same folder again |
| Double-click | Drill into a folder |

Up stops at the folder you originally scanned. To go higher, pick the parent with Choose folder.

## What exactly is counted

| Item | Treatment |
|------|-----------|
| Regular files | Counted by their reported size in bytes |
| Symbolic links | Skipped, so a link cannot make a folder look bigger or loop |
| Unreadable files and folders | Skipped silently |
| Empty folders | Listed with size 0 |

Sizes are apparent file sizes, not blocks on disk. A tiny file occupies at least one block on most file systems, and sparse or compressed files can use less space than their length. Expect the totals to differ a little from what your operating system reports for "size on disk".

## Memory and speed

The scan walks the tree once, from the leaves upward, adding each folder's files to the totals of its children. Only folder totals and the 300 biggest files seen are kept in memory, so even a very large drive needs only modest memory. Speed depends on the disk: an SSD handles a home folder in seconds, a network share or spinning disk takes noticeably longer. Cold caches are slower than warm ones, so a second scan is usually quicker.

## Settings storage

dusky stores one thing, the last scanned folder, in `state.json`:

- Linux and macOS: `~/.config/dusky/`
- Windows: `%APPDATA%\dusky\`

It does not start scanning on launch. Press Rescan if you want to measure that folder again.

## Hunting for space: a short routine

1. Scan the top of the drive or your home folder and note which one or two rows have the long bars.
2. Double-click the biggest, and repeat until the bars are spread across many small rows. That is where the bulk stops hiding.
3. Compare against the largest-files list. If one entry accounts for most of a folder, you have found a single culprit such as a disk image or a forgotten video.
4. Handle the deletion yourself in your file manager, then press Rescan to confirm the number fell.

## Troubleshooting

- Nothing happens after picking a folder: the status line will say Scanning until the walk completes. A very large tree on a slow disk can sit on one message for a while.
- Sizes look smaller than your file manager says: see the section on what is counted. Folders full of tiny files show the biggest gap.
- A folder you expected is missing: it may be unreadable for your user account, or it may be a symbolic link.
- The window will not open: check that your Python includes Tk, using `python3 -m tkinter`.

## Known gaps

- Windows-specific quirks such as junctions are treated as ordinary directories by Python and may be counted or skipped depending on the version.
- The largest-files list keeps the top 300 files for the whole scan. Drilling into a small folder may therefore show fewer than 20 entries when most of its files are small compared to the rest of the tree.
- There is no pie chart or treemap; the bars are text.
- Hard links are counted once per path.
- The view does not refresh by itself when files change. Rescan to update.
- No built-in way to open a folder in your file manager yet.

## Planned

- Reveal in file manager from the context menu.
- Export the current view as CSV.
- Choice between apparent size and on-disk size.
- Optional ignore list for mounted volumes.

## Licence

MIT.
