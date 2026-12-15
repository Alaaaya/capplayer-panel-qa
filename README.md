Isolated Android runtime QA

Only the test workflow and original test code are stored here. Application binaries are read from a temporary authenticated HTTPS transfer and are never committed or uploaded as artifacts. Credentials are repository secrets, never literals. Standard public-repository Linux runners only, no paid runners, caches or artifact storage. Manual dispatch only. Tests operate on the new separate-package installation in an isolated emulator and never uninstall the original application.
