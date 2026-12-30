# Noticing Changes

While a site is served during writing, each saved change starts an update of the site. No command uses this yet: a driver runs the real loop with a stand-in that only notes when an update started and what it saw.

## Sub-features

- A save starts one update after a quiet time of 10 ms, or after 200 ms while saves go on. Two updates never run at once.
- The content folder may be deleted and made again, moved away or replaced. This is noticed within about 250 ms, and so is a change of the configuration.
- New nested folders and links to folders inside the content count too.
- A change that the system does not report is found by looking at all files. Beside a watcher that takes at most 1% of a core, so it can take over a second.
- Where the content cannot be watched, one line on stderr says so, and looking at all files is the only way. It takes at most 5% of a core. Every 10 seconds it tries again to watch.
- When a watcher stops working, looking at all files takes over at once. The wait between two looks is 20 times as long as one look, and at least 250 ms. With 10,000 folders that is about a second, and more on a busy machine.
- An update that traps ends the program with a message and exit code 101. It never stays open without updating.
- Nothing starts an update by itself, also not a cache written inside the content folder.
- On SIGINT and SIGTERM the running update ends first, then the process ends.

## How to get to it (user POV)

`run_updates(project, content, stop)` in `pkg/cli/src/update_loop.blood`, with a `SiteUpdate` that updates the site.

## Driving it with verify-blood-docs.sh

```sh
.cursor/skills/verify-blood-docs/scripts/build-watch-driver.sh /tmp/watch-driver
python3 .cursor/skills/verify-blood-docs/scripts/check-watch.py /tmp/watch-driver
```

All cases run one after another, since together they would disturb the times. To run some of them, add their names: `saves`, `many`, `folders`, `nested`, `storms`, `without`, `lost`, `retries`, `traps`, `unheard`, `config`, `rest`, `alone`, `ends`. `WATCH_DIR` names the folder for the test sites. Each line that starts with `ok` gives the time from the last change to the start of the update that saw it. The last line must be `PASS`.

## Gotchas

- `without` and `alone` allow the process so few open files that no watcher can be made. They check for the message, since a watcher that works after all would make the numbers meaningless.
- `expect` waits only 0.4 seconds unless a case says otherwise. With more time the look at all files would hide a watcher that hears nothing.
- `rest` and `alone` measure for 30 seconds each. The limits are for a machine that is not overloaded.
- Checked on Linux only. macOS has another watcher and is untried.
