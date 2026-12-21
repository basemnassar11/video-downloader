"""The settings file: where it lives, loading it, and the few things remembered between runs."""
import datetime
import os

from gi.repository import GLib


SETTINGS = ("video-downloader", "settings.ini")


def settings_path():
    return os.path.join(GLib.get_user_config_dir(), *SETTINGS)


def load_settings():
    """The settings file as a KeyFile; empty when it is missing or unreadable."""
    kf = GLib.KeyFile()
    try:
        kf.load_from_file(settings_path(), GLib.KeyFileFlags.NONE)
    except GLib.Error:
        return GLib.KeyFile()  # a half-loaded corrupt file must not leak into what we save back
    return kf


def remembered_folder():
    """The last Save folder the user picked, if it is usable right now; None otherwise."""
    try:
        folder = load_settings().get_string("save", "folder")
    except GLib.Error:
        return None  # not stored yet: use the default
    return folder if os.path.isdir(folder) and os.access(folder, os.W_OK) else None


def remembered_parallel():
    """Whether the Parallel downloads menu setting was left on; off when unset or unreadable."""
    try:
        return load_settings().get_boolean("save", "parallel_downloads")
    except GLib.Error:
        return False


def remembered_audio_only():
    """Whether the Audio only switch was left on; off when unset or unreadable."""
    try:
        return load_settings().get_boolean("save", "audio_only")
    except GLib.Error:
        return False


def engine_checked_today():
    """Whether the daily Engine update check already got an answer today; false when unset or unreadable."""
    try:
        return load_settings().get_string("save", "engine_checked") == str(datetime.date.today())
    except GLib.Error:
        return False


def remember_engine_checked():
    remember("engine_checked", str(datetime.date.today()))


def remember(key, value):
    """Store one setting (Save folder, Parallel downloads, Audio only, Engine check date); a failed write is ignored."""
    kf = load_settings()
    (kf.set_boolean if isinstance(value, bool) else kf.set_string)("save", key, value)
    try:
        os.makedirs(os.path.dirname(settings_path()), exist_ok=True)
        kf.save_to_file(settings_path())
    except (OSError, GLib.Error):
        pass
