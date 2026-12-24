# Publishing the upgrade

The source package is ready to review and test. The upgrade should be reviewed on the separate portfolio branch before merging into main.

## Use the included files

Extract the archive into a new directory to run and inspect it. To update the existing repository safely, use a separate branch from `main` and copy the extracted project files into it (including the hidden `.github` folder and `.gitignore`). The prior original code is retained in Git history, not bundled with this version.

```sh
git clone https://github.com/yogeshwaran932/DATANEXUS.git
cd DATANEXUS
git switch -c datanexus-2.0-portfolio
# Copy the extracted files here, allowing the README, .gitignore and compatibility launcher to be replaced.
git add .
git commit -m "Rebuild DataNexus as a secure modular database studio"
git push -u origin datanexus-2.0-portfolio
```

Open a pull request against main. Check Actions for both Python test jobs, isolated MySQL integration, and Windows packaging. After a native Windows smoke test and review of third-party redistribution and licensing obligations, publish a tagged release with the Windows build.

## Security follow-up

Any active database password that appeared in the original commit history must be invalidated and replaced on the associated MySQL account (and elsewhere if reused). This cannot be done from application source code. If a history rewrite is required, coordinate it with collaborators and fork owners; a normal merge will not erase old commits. Do not add replacement credentials to the repository.
