# Contributing

Thank you for helping. Please write code, comments, commit messages and issues in English.

## Translations

Every language is one file in [`slide_to_shutdown/locales/`](slide_to_shutdown/locales/). Nothing has to be
compiled or registered.

**Add a language**

1. Copy `en.json` to `<code>.json`, for example `sv.json` or `zh_TW.json`.
2. Translate the values. Keep the keys. Set `_name` to the name of the language in that language.
   If no speaker of the language has checked the texts (for example machine translation), append ` (Beta)`.
3. Look at it without shutting anything down: `./slide-to-shutdown --test --lang <code>`
4. Run `python3 -m unittest discover -s tests`. If the translation has been checked by a speaker, add the code
   to `REVIEWED` in `tests/test_i18n.py`.

The desktop launcher gets its translated texts from the same files when `./install.sh` runs.

**Review a Beta translation:** correct the texts, remove ` (Beta)` from `_name`, add the code to `REVIEWED`
and update the table in the README. A pull request that says which language you speak is enough.

## Code

- Keep it small. The program does one thing.
- **Nothing in the tests may ever shut down the computer.** In particular, never run `PowerOff()` without an
  own command in a test.
- Before a pull request:

  ```sh
  ruff check . slide-to-shutdown
  shellcheck install.sh uninstall.sh scripts/*.sh tests/run_virtual.sh
  python3 -m unittest discover -s tests
  tests/run_virtual.sh          # needs kwin_wayland; not part of the automated checks on GitHub
  ```

## Bug reports

Please include your distribution, Plasma version (`plasmashell --version`), the output of
`slide-to-shutdown --test` in a terminal and your configuration file, if you have one.
