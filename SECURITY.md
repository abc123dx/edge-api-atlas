# Security policy

## Supported version

Security fixes are applied to the latest release.

## Reporting

Use the repository's private vulnerability reporting feature for suspected
security issues. Do not include live credentials, private runtime output, or
personal data in a public issue.

## Security boundaries

The probe suite:

- executes a bundled, reviewed JavaScript file;
- makes no network request;
- passes a minimized environment to child runtimes;
- does not evaluate downloaded code;
- writes reports only to explicitly requested paths.

Running an untrusted runtime binary is outside this project's security model.
