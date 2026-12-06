import ftplib
import os
from pathlib import Path
import ssl


def raise_walk_error(error):
    raise error


def main():
    host = os.environ["FTP_HOST"]
    username = os.environ["FTP_USERNAME"]
    password = os.environ["FTP_PASSWORD"]
    if host == "ftp.example.com":
        raise ValueError("Replace the FTP_HOST placeholder in the deployment workflow")
    if not username or not password:
        raise ValueError("Set the FTP_USERNAME and FTP_PASSWORD repository secrets")

    source = Path("www")
    if not source.is_dir():
        raise FileNotFoundError(f"Website directory not found: {source}")

    with ftplib.FTP_TLS(context=ssl.create_default_context(), timeout=30) as ftp:
        ftp.connect(host, int(os.environ["FTP_PORT"]))
        ftp.auth()
        ftp.login(username, password)
        ftp.prot_p()
        ftp.cwd("www")
        remote_root = ftp.pwd()

        for directory, _, filenames in os.walk(source, onerror=raise_walk_error):
            local_directory = Path(directory)
            ftp.cwd(remote_root)
            for part in local_directory.relative_to(source).parts:
                try:
                    ftp.cwd(part)
                except ftplib.error_perm:
                    ftp.mkd(part)
                    ftp.cwd(part)

            for filename in sorted(filenames):
                local_file = local_directory / filename
                print(f"Uploading {local_file}", flush=True)
                with local_file.open("rb") as file:
                    ftp.storbinary(f"STOR {filename}", file)

        ftp.quit()


if __name__ == "__main__":
    main()
