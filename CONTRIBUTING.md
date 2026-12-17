# Contributing

Start from main and use a short feature branch. Keep a change focused and add a regression test for every bug. Run the checks in [README](README.md) before submitting a pull request. Format Python with Ruff and TypeScript with Prettier.

For a new integration document the configuration, expected output, permissions, data leaving the service and whether repeating an action is safe. Use mocked provider responses in tests. Keep credentials, webhook endpoints, environment files and private run data out of commits, issue reports and screenshots.

Use Conventional Commits and update [decisions](docs/DECISIONS.md) when changing an architectural boundary.
