# Preview A Site

`blood-docs preview` shows a finished site in a browser on the same machine, at the `base_path` it was built for, until Ctrl-C.

## Sub-features

- `blood-docs preview [DIR] [--out DIR] [--port N]` prints one line with the address and serves the output folder. It never builds. A folder without a finished site gives an error that names `blood-docs build`.
- Port 4000, or the next free one of ten, with a message. A taken `--port` is an error, and `--port 0` lets the system choose.
- Addresses with and without `clean_urls`. A folder without its last `/` and the addresses above `base_path` lead on with a 302.
- Unknown addresses get status 404 with the site's `404.html` or `404/index.html`, or else a short text.
- `GET` and `HEAD`, a type for each kind of file, `Cache-Control: no-cache` and an ETag, so an unchanged file is not sent again.
- Only 127.0.0.1 is served, and only for requests whose `Host` is `localhost`, `127.0.0.1` or `[::1]`.
- Only files of the output folder are served, without hidden ones. Symbolic links may lead to other files in it. The `base_path` itself may have hidden names.

## How to get to it (user POV)

```sh
blood-docs build website
blood-docs preview website
```

Open the printed address, and press Ctrl-C to stop.

## Driving it with verify-blood-docs.sh

```sh
S=.cursor/skills/verify-blood-docs/scripts
$S/verify-blood-docs.sh drive preview -- bash -c "python3 $PWD/$S/check-preview.py \"\$BDOCS_BIN\""
```

It builds a small site, starts the real server on free ports and speaks to it over sockets, with proper requests, attempts to get out of the folder, foreign names, broken requests, 300 connections and a client that never finishes. Then it stops the server with the signal of Ctrl-C. It takes about 20 seconds, most of them for the slow client, and ends with `PASS`. Everything it starts is stopped again, also after a failure.

`blood test pkg/cli/src/serve_tests.blood` asks the same kind of questions in memory, without sockets.

## Gotchas

- The address shown is 127.0.0.1. `localhost` works too unless another program listens at the same port of `::1`, which many browsers try first.
- The `base_path`, `clean_urls` and output folder come from the configuration as it is now. After changing them, build again.
- A `base_path` such as `/döcs` is encoded in the printed line and in redirects, and decoded to compare it with requests. The configuration refuses one with an encoded slash, backslash or control character. If it ever accepts one, `BD_PREVIEW_BASE_PATH` stops the command, because no request could match it.
- A page can point its own name at 127.0.0.1 and ask the browser for this server. The check of `Host` stops that, so do not loosen it.
- A file is read for each request, so a new build shows after a reload. It has to fit in memory, up to 256 MiB, and there are no byte ranges, which some browsers need for videos.
- The package `http` reads the requests and sets the limits: 8 KiB and 32 fields before the body, 128 connections, and 15 seconds for a whole request. Its TLS code is not used.
