#!/usr/bin/env python3
# SPDX-License-Identifier: AGPL-3.0-only
"""Prepare the pinned Microsoft ONNX Runtime package for local SwiftPM use."""

import argparse
import hashlib
import json
import plistlib
import shutil
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
VERSION = "1.24.2"
PACKAGE = f"microsoft.ml.onnxruntime.{VERSION}.nupkg"
NUGET_URL = (
    f"https://api.nuget.org/v3-flatcontainer/microsoft.ml.onnxruntime/{VERSION}/{PACKAGE}"
)
# Verified against the packageHash in NuGet's 2026.02.19.17.22.21 catalog entry.
PACKAGE_SIZE = 124_756_536
PACKAGE_SHA256 = "782564d3d68e87269ea1812cc94710ad06fe014faf093f01a6f89d0bd58719d3"
IOS_ARCHIVE = "runtimes/ios/native/onnxruntime.xcframework.zip"
MAC_LIBRARY = "runtimes/osx-arm64/native/libonnxruntime.dylib"
NUGET_HEADERS = "build/native/include/"
XCFRAMEWORK_NAME = "onnxruntime.xcframework"
FRAMEWORK_NAME = "onnxruntime.framework"
DEFAULT_OUTPUT = ROOT / ".build" / "onnx-runtime" / XCFRAMEWORK_NAME
IOS_SLICES = ("ios-arm64", "ios-arm64_x86_64-simulator")
RECEIPT_FILE = "maia-runtime-receipt.json"
RECEIPT_FORMAT = 1


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as source:
        for block in iter(lambda: source.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def verify_archive(archive: Path) -> None:
    if archive.stat().st_size != PACKAGE_SIZE or sha256(archive) != PACKAGE_SHA256:
        raise ValueError(f"NuGet archive does not match the pinned size and SHA-256: {archive}")


def download_archive(cache: Path) -> Path:
    cache.mkdir(parents=True, exist_ok=True)
    archive = cache / PACKAGE
    if archive.exists() or archive.is_symlink():
        try:
            if not archive.is_file() or archive.is_symlink():
                raise ValueError(f"Expected a regular NuGet archive: {archive}")
            verify_archive(archive)
        except (OSError, ValueError) as error:
            raise ValueError(f"{error}\nMove the cached archive aside and rerun to download it again.") from error
        return archive

    with tempfile.TemporaryDirectory(prefix="onnxruntime-download-", dir=cache) as temporary:
        candidate = Path(temporary) / PACKAGE
        subprocess.run(
            ["curl", "--fail", "--location", "--silent", "--show-error", "--proto", "=https",
             "--connect-timeout", "30", "--retry", "2", "--output", str(candidate), NUGET_URL],
            check=True,
        )
        verify_archive(candidate)
        candidate.replace(archive)
    return archive


def copy_entry(archive: zipfile.ZipFile, entry: str, destination: Path) -> None:
    destination.parent.mkdir(parents=True, exist_ok=True)
    with archive.open(entry) as source, destination.open("wb") as target:
        shutil.copyfileobj(source, target)


def prepare_ios_slices(archive: zipfile.ZipFile, work: Path, output: Path) -> list:
    nested = work / Path(IOS_ARCHIVE).name
    copy_entry(archive, IOS_ARCHIVE, nested)
    with zipfile.ZipFile(nested) as ios:
        metadata = plistlib.loads(ios.read(f"{XCFRAMEWORK_NAME}/Info.plist"))
        slices = {entry["LibraryIdentifier"]: entry for entry in metadata["AvailableLibraries"]}
        for identifier in IOS_SLICES:
            prefix = f"{XCFRAMEWORK_NAME}/{identifier}/{FRAMEWORK_NAME}/"
            entries = [name for name in ios.namelist() if name.startswith(prefix) and not name.endswith("/")]
            for name in entries:
                relative = Path(name).relative_to(XCFRAMEWORK_NAME)
                if ".." in relative.parts:
                    raise ValueError(f"Unexpected path in Microsoft iOS archive: {name}")
                copy_entry(ios, name, output / relative)
            for required in ("Info.plist", "onnxruntime", "Headers/onnxruntime_c_api.h"):
                if not (output / identifier / FRAMEWORK_NAME / required).is_file():
                    raise ValueError(f"Microsoft iOS archive is missing {identifier}/{required}")
    return [slices[identifier] for identifier in IOS_SLICES]


def prepare_macos_slice(archive: zipfile.ZipFile, output: Path) -> dict:
    identifier = "macos-arm64"
    framework = output / identifier / FRAMEWORK_NAME
    version = framework / "Versions" / "A"
    binary = version / "onnxruntime"
    copy_entry(archive, MAC_LIBRARY, binary)
    binary.chmod(0o755)

    for entry in archive.namelist():
        if entry.startswith(NUGET_HEADERS):
            name = entry[len(NUGET_HEADERS):]
            if name.endswith(".h") and "/" not in name:
                copy_entry(archive, entry, version / "Headers" / name)

    resources = version / "Resources"
    resources.mkdir()
    with (resources / "Info.plist").open("wb") as info:
        plistlib.dump({
            "CFBundleDevelopmentRegion": "en",
            "CFBundleExecutable": "onnxruntime",
            "CFBundleIdentifier": "ai.onnxruntime",
            "CFBundleInfoDictionaryVersion": "6.0",
            "CFBundleName": "onnxruntime",
            "CFBundlePackageType": "FMWK",
            "CFBundleShortVersionString": VERSION,
            "CFBundleSupportedPlatforms": ["MacOSX"],
            "CFBundleVersion": VERSION,
            "LSMinimumSystemVersion": "14.0",
        }, info)

    (framework / "Versions" / "Current").symlink_to("A")
    for name in ("Headers", "Resources", "onnxruntime"):
        (framework / name).symlink_to(f"Versions/Current/{name}")

    # NuGet distributes a plain dylib. Its install name must match the new framework layout.
    subprocess.run(
        ["xcrun", "install_name_tool", "-id",
         f"@rpath/{FRAMEWORK_NAME}/Versions/A/onnxruntime", str(binary)],
        check=True,
    )
    subprocess.run(["codesign", "--force", "--sign", "-", "--timestamp=none", str(framework)], check=True)
    subprocess.run(["codesign", "--verify", "--strict", str(framework)], check=True)
    return {
        "BinaryPath": f"{FRAMEWORK_NAME}/Versions/A/onnxruntime",
        "LibraryIdentifier": identifier,
        "LibraryPath": FRAMEWORK_NAME,
        "SupportedArchitectures": ["arm64"],
        "SupportedPlatform": "macos",
    }


def runtime_receipt(output: Path) -> dict:
    files = {}
    for path in output.rglob("*"):
        relative = path.relative_to(output).as_posix()
        if relative == RECEIPT_FILE:
            continue
        if path.is_symlink():
            files[relative] = {"symlink": path.readlink().as_posix()}
        elif path.is_file():
            files[relative] = {"sha256": sha256(path)}
        elif not path.is_dir():
            raise ValueError(f"Unexpected file type in runtime framework: {path}")
    return {
        "format": RECEIPT_FORMAT,
        "runtimeVersion": VERSION,
        "archiveURL": NUGET_URL,
        "archiveBytes": PACKAGE_SIZE,
        "archiveSHA256": PACKAGE_SHA256,
        "files": files,
    }


def verify_output(output: Path) -> None:
    try:
        if output.is_symlink() or not output.is_dir():
            raise ValueError("Expected an XCFramework directory")
        receipt = output / RECEIPT_FILE
        if receipt.is_symlink() or not receipt.is_file():
            raise ValueError("Provisioning receipt is missing")
        if json.loads(receipt.read_text(encoding="utf-8")) != runtime_receipt(output):
            raise ValueError("Provisioning receipt does not match the pinned runtime or framework files")
    except (OSError, ValueError) as error:
        raise ValueError(
            f"{output}: {error}\nMove this output aside and rerun the provisioner to rebuild it."
        ) from error


def provision(archive_path: Path, output: Path) -> None:
    with tempfile.TemporaryDirectory(prefix="onnxruntime-prepare-", dir=output.parent) as temporary:
        work = Path(temporary)
        staged = work / XCFRAMEWORK_NAME
        staged.mkdir()
        with zipfile.ZipFile(archive_path) as archive:
            libraries = prepare_ios_slices(archive, work, staged)
            libraries.append(prepare_macos_slice(archive, staged))
            for notice in ("LICENSE", "ThirdPartyNotices.txt"):
                copy_entry(archive, notice, staged / notice)
        with (staged / "Info.plist").open("wb") as xcframework_info:
            plistlib.dump({
                "AvailableLibraries": libraries,
                "CFBundlePackageType": "XFWK",
                "XCFrameworkFormatVersion": "1.0",
            }, xcframework_info)
        (staged / RECEIPT_FILE).write_text(
            json.dumps(runtime_receipt(staged), indent=2, sort_keys=True) + "\n",
            encoding="utf-8",
        )
        if output.exists() or output.is_symlink():
            verify_output(output)
            return
        staged.rename(output)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    if sys.version_info < (3, 9):
        parser.error("Python 3.9 or later is required.")
    parser.add_argument("--archive", type=Path, help="Use a previously downloaded, verified NuGet archive.")
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT, help="Destination .xcframework path.")
    args = parser.parse_args()
    output = args.output.absolute()
    if output.name != XCFRAMEWORK_NAME:
        parser.error(f"Choose a destination named {XCFRAMEWORK_NAME}: {output}")
    output.parent.mkdir(parents=True, exist_ok=True)
    try:
        archive = args.archive
        if archive is not None:
            verify_archive(archive)
        if output.exists() or output.is_symlink():
            verify_output(output)
            print(f"Verified Microsoft ONNX Runtime {VERSION}: {output}")
            return
        if archive is None:
            archive = download_archive(DEFAULT_OUTPUT.parent / "downloads")
        provision(archive, output)
    except (OSError, ValueError, KeyError, zipfile.BadZipFile, subprocess.CalledProcessError) as error:
        parser.exit(1, f"ONNX Runtime provisioning failed: {error}\n")
    print(f"Prepared Microsoft ONNX Runtime {VERSION}: {output}")


if __name__ == "__main__":
    main()
