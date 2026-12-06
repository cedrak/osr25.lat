import os
from pathlib import Path
from pathlib import PurePosixPath

import paramiko


class VerifyHostFingerprint(paramiko.MissingHostKeyPolicy):
    def __init__(self, fingerprint):
        self.fingerprint = fingerprint

    def missing_host_key(self, client, hostname, key):
        if key.fingerprint != self.fingerprint:
            raise paramiko.SSHException(f"Host key fingerprint mismatch for {hostname}")


def raise_walk_error(error):
    raise error


def main():
    host = os.environ["FTP_HOST"]
    port = int(os.environ["FTP_PORT"])
    username = os.environ["FTP_USERNAME"]
    password = os.environ["FTP_PASSWORD"]
    fingerprint = os.environ["SFTP_HOST_KEY_FINGERPRINT"]
    if host == "ftp.example.com":
        raise ValueError("Replace the FTP_HOST placeholder in the deployment workflow")
    if not username or not password:
        raise ValueError("Set the FTP_USERNAME and FTP_PASSWORD repository secrets")
    if not fingerprint:
        raise ValueError("Set SFTP_HOST_KEY_FINGERPRINT to the verified SHA256 host key fingerprint")

    source = Path("www")
    if not source.is_dir():
        raise FileNotFoundError(f"Website directory not found: {source}")

    with paramiko.SSHClient() as client:
        client.set_missing_host_key_policy(VerifyHostFingerprint(fingerprint))
        client.connect(
            host, port=port, username=username, password=password,
            timeout=30, auth_timeout=30, banner_timeout=30,
            allow_agent=False, look_for_keys=False,
        )
        with client.open_sftp() as sftp:
            sftp.chdir("www")
            remote_root = PurePosixPath(sftp.normalize("."))

            for directory, _, filenames in os.walk(source, onerror=raise_walk_error):
                local_directory = Path(directory)
                remote_directory = remote_root
                for part in local_directory.relative_to(source).parts:
                    remote_directory /= part
                    try:
                        sftp.stat(str(remote_directory))
                    except FileNotFoundError:
                        sftp.mkdir(str(remote_directory))

                for filename in sorted(filenames):
                    local_file = local_directory / filename
                    print(f"Uploading {local_file}", flush=True)
                    sftp.put(str(local_file), str(remote_directory / filename))


if __name__ == "__main__":
    main()
