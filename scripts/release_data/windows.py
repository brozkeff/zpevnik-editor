"""Reviewed Windows components of the pinned python-build-standalone build.

Hashes are from cpython-3.15.2+20261201-x86_64-pc-windows-msvc-
install_only_stripped.tar.gz, SHA-256:
7090d58def76409618387254c06a0201a2a6edc87c6cda1e3b743d2449293b8b.
Dependency versions and licenses are from the upstream 20261201 build recipe:
https://github.com/astral-sh/python-build-standalone/blob/20261201/pythonbuild/downloads.json
Tcl binary dependencies are from python/cpython-bin-deps commit
907f3f4de820cb74fc8fb4431a39beae4c690915.
"""

from pathlib import Path

NOTICES = Path(__file__).parent / "notices"


def components(python_root: Path):
    """Return reviewed components and permitted file hashes for the Windows build."""
    del python_root  # Source location and digest are checked by the caller.
    raw = {
        "win-bzip2": (
            "bzip2",
            "1.0.8",
            "bzip2 contributors",
            "bzip2-1.0.6",
            "https://sourceware.org/bzip2/",
            "bzip2",
        ),
        "win-libffi": (
            "libffi",
            "3.8.2",
            "libffi contributors",
            "MIT",
            "https://github.com/libffi/libffi",
            "libffi",
        ),
        "win-mpdecimal": (
            "mpdecimal",
            "4.0.0",
            "Stefan Krah",
            "BSD-2-Clause",
            "https://www.bytereef.org/mpdecimal/",
            "mpdecimal",
        ),
        "win-expat": (
            "Expat",
            "2.9.0",
            "Expat maintainers",
            "MIT",
            "https://github.com/libexpat/libexpat",
            "cpython-expat",
        ),
        "win-xz": (
            "liblzma",
            "5.8.4",
            "XZ Utils contributors",
            "0BSD",
            "https://tukaani.org/xz/",
            "liblzma",
        ),
        "win-zstd": (
            "Zstandard",
            "1.6.0",
            "Meta Platforms and contributors",
            "BSD-3-Clause",
            "https://github.com/facebook/zstd",
            "zstd",
        ),
        "win-openssl": (
            "OpenSSL",
            "3.5.10",
            "OpenSSL Project",
            "Apache-2.0",
            "https://www.openssl.org/",
            "openssl-3",
        ),
        "win-zlib-ng": (
            "zlib-ng",
            "2.2.4",
            "zlib-ng contributors",
            "Zlib",
            "https://github.com/zlib-ng/zlib-ng",
            "zlib-ng",
        ),
        "win-zlib": (
            "zlib",
            "1.3.2",
            "Jean-loup Gailly and Mark Adler",
            "Zlib",
            "https://zlib.net/",
            "zlib-1.3.2",
        ),
        "win-libtommath": (
            "LibTomMath",
            "cpython-bin-deps-907f3f4de820cb74fc8fb4431a39beae4c690915",
            "LibTomMath contributors",
            "Unlicense",
            "https://github.com/libtom/libtommath",
            "libtommath",
        ),
    }
    records = {
        key: dict(
            name=name,
            version=version,
            supplier=supplier,
            license=license_id,
            url=url,
            notices=[NOTICES / f"pbs-20261201-{notice}.txt"],
        )
        for key, (name, version, supplier, license_id, url, notice) in raw.items()
    }
    files = {
        "python315.dll": (
            "cpython",
            "ca1f789efba27dab9e020ae6d479b6338b617dcae97162be1df6d21d77653deb",
            ["win-zlib-ng"],
        ),
        "_bz2.pyd": (
            "cpython",
            "6925dbf680ae22e62d1cb9271161f8718b875df86b3a7a07ac2cf65ccd3cd516",
            ["win-bzip2"],
        ),
        "_ctypes.pyd": (
            "cpython",
            "92345e65a7896c0c70bdb5836ab176fd666665bbd5241bc37dc8bb5b04fad4fe",
            ["win-libffi"],
        ),
        "_decimal.pyd": (
            "cpython",
            "9df78f10ec9a10c2a8d116268b49e81206c391beb10261aa5a7d906dae3ee3d5",
            ["win-mpdecimal"],
        ),
        "_elementtree.pyd": (
            "cpython",
            "ebd954655c38f973c6bf7be367c7fb14a2a89d15a2ba1611ac46595139eeb908",
            [],
        ),
        "_hashlib.pyd": (
            "cpython",
            "4737609e75d5b96ddba5a4c0e159d3ba6467f49da07a136a1c04498c21008c78",
            ["win-openssl"],
        ),
        "_lzma.pyd": (
            "cpython",
            "38278a89ecaae461331147ab0d22c2512558a588752571668d5a57ec7908e02a",
            ["win-xz"],
        ),
        "_socket.pyd": (
            "cpython",
            "4a692a845600edc19503bb630e823a1f1a2600cb74f3eda1b7171f29c4b0e310",
            [],
        ),
        "_ssl.pyd": (
            "cpython",
            "7e47f96696f0ff03604594b8f06e3eca45c447446fb82e890ce4cfb56fe582e4",
            ["win-openssl"],
        ),
        "_tkinter.pyd": (
            "cpython",
            "c61732536fc406d7bb8eeb45df0456798d57db88c69272b4883047b4e3c89a6f",
            ["tcl", "tk"],
        ),
        "_zstd.pyd": (
            "cpython",
            "1caad7a5aad34aa6a707ec4fddb0e61e0373ff94641800841701241a0841502f",
            ["win-zstd"],
        ),
        "libcrypto-3-x64.dll": (
            "win-openssl",
            "39ca3c30cd7c0b71f5231473ab0b16b15fb52b2aa3bdcbec2f6e67c5f65a561c",
            [],
        ),
        "libffi-8.dll": (
            "win-libffi",
            "f679e8952b4fa54cde75a0de3220b367141b05a5ac8002d3e1a385812663f1ad",
            [],
        ),
        "libssl-3-x64.dll": (
            "win-openssl",
            "251addf923cb9cf2a05fee982903f5ec6a8d477e49ce5160101d1cfb70c053e8",
            [],
        ),
        "libtommath.dll": (
            "win-libtommath",
            "2d760fefb452665b6af8c8d9d29f3a8378f10fc0847cdd9938ea0cb5edf1d573",
            [],
        ),
        "pyexpat.pyd": (
            "cpython",
            "ffdffe7c70ad7871a5234a91c856932e216f828bd40ec43cda6fa882a9bc2c36",
            ["win-expat"],
        ),
        "select.pyd": (
            "cpython",
            "9c28f4b83ee6aa0d1baa8b0a5a29371865e6603ab8fe584c181d9efcda07b3f7",
            [],
        ),
        "tcl9tk90.dll": (
            "tk",
            "31f625c52e65d29d126e710ed8bab2ec964cb770e4fc59bc329dfff02cb6ddcf",
            ["tcl"],
        ),
        "unicodedata.pyd": (
            "cpython",
            "841f6dd81222baad497d167c86a7f7fddae495307b3cb7adf9f22e81ba20e945",
            [],
        ),
        "zlib1.dll": (
            "win-zlib",
            "f07195206534ebb1fe75093d4ec6c54a7a9227281b0c09d2113465b71da9e900",
            [],
        ),
    }
    return records, files
