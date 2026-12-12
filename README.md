# Locale Audit

Locale Audit checks JSON translation dictionaries used by React apps with
i18next-style interpolation. It reports missing or extra keys, incompatible value
types, and changed interpolation variables such as `{{name}}`.

## Run locally

Requires Python 3.10 or later. Run these commands from the repository root.

```sh
python3 locale_audit.py examples/en.json examples/nl.json
python3 locale_audit.py locales/en.json locales/nl.json locales/fr.json
```

The first file is the reference locale. Pass one or more target files after it.
Use the command as a CI step to catch translation drift before merging.

| Exit code | Meaning |
| --- | --- |
| 0 | All target files passed |
| 1 | At least one audit finding |
| 2 | Invalid input or command usage |

This tool compares translation structure and variable names. Translation quality,
pluralization rules, and message rendering should be checked in the application.

## Contributing

For bugs, include the smallest example JSON files that reproduce the problem and
the command you ran. For proposed checks, describe the translation convention
and include an example of a valid change that the check should allow.

Released under the MIT License. See [LICENSE](LICENSE).
