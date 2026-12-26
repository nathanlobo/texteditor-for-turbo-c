# Contributing to Turbo C Editor

Bug reports, fixes, documentation improvements, and proposals from students, lab instructors, and maintainers are welcome.

## Report a bug or propose a feature

Search the [existing issues](https://github.com/nathanlobo/texteditor-for-turbo-c/issues) and use the matching template. For compile or run problems, include a minimal C or C++ example, the Turbo C++ and DOSBox versions, and the relevant output from the editor. Redact personal paths and use source you can share.

For a feature, describe the lab or development workflow it would improve and give an example of how you would use it. Open an issue early for changes to project layout, compiler behavior, or packaging so the maintainer can discuss compatibility with existing setups.

## Send a pull request

1. Fork the repository, make a branch from `main`, and follow the [source setup](README.md#run-from-source) if you need the desktop editor.
2. Keep the change focused and add or update tests for affected behavior. Parser tests need only Python and pytest.
3. Run the checks below from the repository root.
4. For editor, compiler, or DOSBox changes, test on Windows with a configured installation. Report what you verified, such as opening and saving a file, compiling it, running it, or linking a graphics sample.
5. Open a pull request against `main`, link the related issue, and include the commands and any manual checks you ran. Include screenshots for visible UI changes.

```powershell
python -m pip install pytest
python -m pytest
```

GitHub Actions runs the parser suite on pushes and pull requests. The maintainer reviews changes for correctness, compatibility with supported lab workflows, and reproducibility before merging. Keep discussion focused on the work and treat other contributors respectfully. Contributions are made under the repository's [MIT License](LICENSE).
