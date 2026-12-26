"""Čtení a CDATA-preserving atomický zápis XML databáze Zpěvník / Zpěvník+."""

from __future__ import annotations

import os
import tempfile
import xml.etree.ElementTree as ET
from pathlib import Path

from zpevnik_editor.models import (
    OPTIONAL_SONG_TAGS,
    REQUIRED_SONG_TAGS,
    XML_NAMESPACE,
    Database,
    Playlist,
    PlaylistEntry,
    Song,
)


class XmlFormatError(ValueError):
    """Chyba struktury nebo parsování vstupního XML."""


def _local_name(tag: str) -> str:
    if tag.startswith("{"):
        return tag.split("}", 1)[1]
    return tag


def _extract_namespace(tag: str) -> str:
    if tag.startswith("{"):
        return tag[1:].split("}", 1)[0]
    return ""


def _wrap_cdata(value: str) -> str:
    """Zabalí text do CDATA a bezpečně rozdělí případnou sekvenci `]]>`."""
    safe = value.replace("]]>", "]]]]><![CDATA[>")
    return f"<![CDATA[{safe}]]>"


def _escape_single_quoted_attr(value: str) -> str:
    """Escapuje hodnotu XML atributu uzavřenou v apostrofech."""
    return (
        value.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace("'", "&apos;")
    )


def parse_xml_text(content: str, source_path: Path | None = None) -> Database:
    """Načte databázi z XML řetězce."""
    try:
        root = ET.fromstring(content)
    except ET.ParseError as exc:
        raise XmlFormatError(f"Neplatné XML: {exc}") from exc

    if _local_name(root.tag) != "InetSongDb":
        raise XmlFormatError(
            f"Neočekávaný kořenový element '{_local_name(root.tag)}', očekáváno 'InetSongDb'."
        )

    namespace = _extract_namespace(root.tag) or XML_NAMESPACE
    songs: list[Song] = []
    playlists: list[Playlist] = []
    has_playlists_element = False
    known_song_tags = set(REQUIRED_SONG_TAGS) | set(OPTIONAL_SONG_TAGS)

    for child in root:
        name = _local_name(child.tag)
        if name == "song":
            fields: dict[str, str] = {}
            extra: dict[str, str] = {}
            for sub in child:
                sub_name = _local_name(sub.tag)
                text = sub.text if sub.text is not None else ""
                if sub_name in known_song_tags:
                    fields[sub_name] = text
                else:
                    extra[sub_name] = text
            songs.append(
                Song(
                    song_id=fields.get("ID", ""),
                    lang=fields.get("lang", ""),
                    songtext=fields.get("songtext", ""),
                    author=fields.get("author", ""),
                    author_id=fields.get("authorId", ""),
                    groupname=fields.get("groupname", ""),
                    title=fields.get("title", ""),
                    youtube=fields.get("youtube"),
                    step=fields.get("step"),
                    extra_tags=extra,
                )
            )
        elif name == "playlists":
            has_playlists_element = True
            for pl_el in child:
                if _local_name(pl_el.tag) != "playlist":
                    continue
                pl_id = ""
                pl_title = ""
                pl_entries: list[PlaylistEntry] = []
                pl_extra: dict[str, str] = {}
                for sub in pl_el:
                    sub_name = _local_name(sub.tag)
                    if sub_name == "ID":
                        pl_id = sub.text if sub.text is not None else ""
                    elif sub_name == "title":
                        pl_title = sub.text if sub.text is not None else ""
                    elif sub_name == "playlist_songs":
                        for ps in sub:
                            if _local_name(ps.tag) != "playlist_song":
                                continue
                            pl_entries.append(
                                PlaylistEntry(
                                    song_id=ps.attrib.get("id", ""),
                                    source_type=ps.attrib.get("source_type", ""),
                                )
                            )
                    else:
                        pl_extra[sub_name] = sub.text if sub.text is not None else ""
                playlists.append(
                    Playlist(
                        playlist_id=pl_id,
                        title=pl_title,
                        entries=pl_entries,
                        extra_tags=pl_extra,
                    )
                )

    return Database(
        songs=songs,
        playlists=playlists,
        source_path=source_path,
        namespace=namespace,
        has_playlists_element=has_playlists_element,
    )


def load_database(path: Path | str) -> Database:
    """Načte XML soubor databáze v kódování UTF-8."""
    file_path = Path(path)
    # newline="" zachová přesné konce řádků uvnitř songtext (LF/CRLF).
    with file_path.open("r", encoding="utf-8-sig", newline="") as handle:
        content = handle.read()
    return parse_xml_text(content, source_path=file_path)


def serialize_database(db: Database) -> str:
    """Serializuje databázi do XML kompatibilního se Zpěvníkem (s CDATA)."""
    namespace = db.namespace or XML_NAMESPACE
    lines: list[str] = [
        '<?xml version="1.0" encoding="utf-8" standalone="yes"?>',
        f'<InetSongDb xmlns="{namespace}">',
    ]

    for song in db.songs:
        lines.append("    <song>")
        required_pairs = (
            ("ID", song.song_id),
            ("lang", song.lang),
            ("songtext", song.songtext),
            ("author", song.author),
            ("authorId", song.author_id),
            ("groupname", song.groupname),
            ("title", song.title),
        )
        for tag, value in required_pairs:
            lines.append(f"        <{tag}>{_wrap_cdata(value)}</{tag}>")
        if song.youtube is not None and song.youtube != "":
            lines.append(f"        <youtube>{_wrap_cdata(song.youtube)}</youtube>")
        if song.step is not None and song.step != "":
            lines.append(f"        <step>{_wrap_cdata(song.step)}</step>")
        for tag, value in song.extra_tags.items():
            lines.append(f"        <{tag}>{_wrap_cdata(value)}</{tag}>")
        lines.append("    </song>")

    if db.playlists or db.has_playlists_element:
        lines.append("    <playlists>")
        for pl in db.playlists:
            lines.append("        <playlist>")
            lines.append(f"            <ID>{_wrap_cdata(pl.playlist_id)}</ID>")
            lines.append(f"            <title>{_wrap_cdata(pl.title)}</title>")
            for tag, value in pl.extra_tags.items():
                lines.append(f"            <{tag}>{_wrap_cdata(value)}</{tag}>")
            lines.append("            <playlist_songs>")
            for entry in pl.entries:
                sid = _escape_single_quoted_attr(entry.song_id)
                st = _escape_single_quoted_attr(entry.source_type)
                lines.append(f"                <playlist_song id='{sid}' source_type='{st}' />")
            lines.append("            </playlist_songs>")
            lines.append("        </playlist>")
        lines.append("    </playlists>")

    lines.append("</InetSongDb>")
    return "\n".join(lines) + "\n"


def save_database(db: Database, path: Path | str) -> Path:
    """Zapíše databázi atomicky do cílového XML souboru."""
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    payload = serialize_database(db).encode("utf-8")

    fd, tmp_name = tempfile.mkstemp(
        prefix=f".{target.name}.",
        suffix=".tmp",
        dir=str(target.parent),
    )
    tmp_path = Path(tmp_name)
    try:
        with os.fdopen(fd, "wb") as handle:
            handle.write(payload)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(tmp_path, target)
    except BaseException:
        if tmp_path.exists():
            tmp_path.unlink(missing_ok=True)
        raise
    return target
