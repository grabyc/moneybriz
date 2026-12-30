# moneybriz
AI SDLC project

## Start the app
You need [uv](https://docs.astral.sh/uv/) and [nvm](https://github.com/nvm-sh/nvm). The first time, run `nvm install` in this folder to get the right Node version.

```sh
./start.sh
```

Then open http://127.0.0.1:8000. Only this computer can connect.

## Go back to a backup
When it starts, the app copies its data, at most once per day with changes, and keeps the last 5 copies. To go back to one, stop the app with Ctrl+C and run:

```sh
./restore.sh
```

It saves your current data first, so you can undo it. The copies are on the same disk, so they don't help if the computer breaks or is lost.

## Learn more
Development commands are in [CLAUDE.md](CLAUDE.md#commands).

To learn how the app is designed, and why, read [the architecture](docs/architecture/README.md).

To learn how the code works, start with [the guides](docs/guides/README.md).
