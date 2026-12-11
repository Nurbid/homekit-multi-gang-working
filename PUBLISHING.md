# Maintainer checklist

## Test builds

HACS installs the newest GitHub Release that is not marked pre-release. That release stays the stable version.

A change under test is still a GitHub Release, tagged and marked **pre-release**. A git tag alone does not appear in HACS. The pre-release does not replace the stable Latest release. In HACS, open this repository and turn on **Show beta** to install it. Turn that off to stay on the stable release.

Use a beta version in the manifest for that tag, such as `0.1.6b1`. Promote a tested build by publishing a normal release with the final version.

This is a private release candidate. Before uploading or making it public:

1. Confirm the GitHub repository owner and the right to release the code under the included MIT licence. Suggested name: `homekit-multi-gang`.
2. Set the integration manifest's `documentation` to the final repository README URL, set `issue_tracker` to the final Issues URL, and replace the empty `codeowners` array with the confirmed maintainer handle(s). The draft points its documentation field to the official HomeKit Bridge docs as a working placeholder. Do not invent an owner.
3. Set the GitHub description and add topics such as `home-assistant`, `hacs` and `homekit`. Enable private vulnerability reporting before inviting testers.
4. Push to a private repository and run the GitHub Actions jobs. Then review the exact files that will become public. Create the first public GitHub release as tag `v0.1.2`, marked **pre-release**, using the changelog. Do not upload deployment archives or test screenshots from a real household.
5. Test an installation from the public GitHub repository via **HACS → Custom repositories** on a disposable HA setup. Treat default-directory inclusion as a separate submission: [HACS integration packaging](https://hacs.xyz/docs/publish/integration/) and [default inclusion](https://hacs.xyz/docs/publish/include/). A custom repo does not need to wait for the default listing.

## Local validation

```sh
python -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements-test.txt
python -c 'import pyhap'
python -m pytest -q
python -m compileall -q custom_components tests
```

The repository is designed for hassfest and HACS Action checks. CI is not verified until it runs against the final GitHub repository. An original four-switch icon is bundled locally. Review the current default-directory requirements before submitting.
