from abc import ABC
import os
from pathlib import Path
import platform
import shlex
import sys


class RegisterCommand(ABC):

    def __init__(self):
        pass

    def register(self):
        pass

    @staticmethod
    def getCommand():
        if "__compiled__" in globals():
            return sys.executable

        main = Path(__file__).resolve().parent.parent / "main.py"

        return [sys.executable, str(main)]


class RegisterWindowsCommand(RegisterCommand):

    def __init__(self):
        super().__init__()

    def register(self):

        import winreg

        EXE = Path(sys.executable)
        VERB_KEY = r"Software\Classes\*\shell\RunFnbn"

        if not EXE.is_absolute() or not EXE.is_file():
            raise SystemExit(
                f"Set EXE to the full path of fnbn.exe. Current value: {EXE}"
            )

        with winreg.CreateKey(winreg.HKEY_CURRENT_USER, VERB_KEY) as verb:
            winreg.SetValueEx(
                verb, "", 0, winreg.REG_SZ, "This file needs a better Name ..."
            )
            winreg.SetValueEx(verb, "MultiSelectModel", 0, winreg.REG_SZ, "Player")

            with winreg.CreateKey(verb, "command") as command:
                winreg.SetValueEx(
                    command,
                    "",
                    0,
                    winreg.REG_SZ,
                    # f'"{EXE}" -f "%1" --dryrun False',
                    f'cmd.exe /d /v:off /s /c "echo Processing... & "{EXE}" -f "%1" --dryrun False & if errorlevel 1 pause"',
                )


class RegisterLinuxCommand(RegisterCommand):
    def __init__(self):
        super().__init__()

    def register(self):
        super().register()
        RegisterDolphinCommand().register()
        RegisterNautilusCommand().register()


class RegisterDolphinCommand(RegisterCommand):

    def __init__(self):
        super().__init__()

    def register(self):
        super().register()

        desktop = os.environ.get("XDG_CURRENT_DESKTOP", "").lower().split(":")

        # ignore silently if not gnome
        if not "kde" in desktop:
            return

        exe = '"' + '" "'.join(RegisterCommand.getCommand()) + '"'

        data_home = Path(
            os.environ.get("XDG_DATA_HOME") or Path.home() / ".local/share"
        )

        directory = data_home / "kio/servicemenus"
        directory.mkdir(parents=True, exist_ok=True)

        target = directory / "fnbn.desktop"

        target.write_text(
            f"""["Desktop Entry])
Type=Service
MimeType=application/octet-stream;
Actions=RenameWithFnbn;
X-KDE-Priority=TopLevel

[Desktop Action RenameWithFnbn]
Name=This file needs a better Name ...
Icon=edit-rename
Exec={exe} -f %f --dryrun False
""",
            encoding="utf-8",
        )


class RegisterNautilusCommand(RegisterCommand):

    def __init__(self):
        super().__init__()

    def register(self):
        super().register()

        desktop = os.environ.get("XDG_CURRENT_DESKTOP", "").lower().split(":")

        # ignore silently if not kde
        if not "gnome" in desktop:
            return

        exe = shlex.join(RegisterCommand.getCommand())

        directory = Path.home() / ".local/share/nautilus/scripts"

        directory.mkdir(parents=True, exist_ok=True)

        target = directory / "Rename with FNBN"

        target.write_text(
            f"""#!/bin/bash

for file in "$@"; do
    {exe} -f "$file" --dryrun False
done
""",
            encoding="utf-8",
        )

        target.chmod(0o755)


class RegisterOsxCommand(RegisterCommand):

    def __init__(self):
        super().__init__()


class RegisterCommandFactory:

    def _getInstance():
        osname = platform.system()
        match osname:
            case "Linux":
                return RegisterLinuxCommand()
            case "Windows":
                return RegisterWindowsCommand()
            case "Darwin":
                return RegisterOsxCommand()
            case _:
                raise NotImplementedError(f"Unsupported OS: {platform.system()}")
