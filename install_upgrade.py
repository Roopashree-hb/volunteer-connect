"""Copy only project source into the existing Mac project, after making a backup."""
from pathlib import Path
from datetime import datetime
import argparse
import shutil
import sqlite3
import sys

SOURCE=Path(__file__).resolve().parent
EXCLUDE={"venv",".venv",".git","__pycache__",".pytest_cache",".DS_Store"}
SOURCE_DIRS=("routes","services","templates","static/css","static/js","documentation","database","tests","migrations")
SOURCE_FILES=("app.py","config.py","models.py","seed.py","requirements.txt",".gitignore","README.md","pytest.ini",".env.example")
def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("target",help="Path to your existing VolunteerConnect folder")
    args=parser.parse_args()
    target=Path(args.target).expanduser().resolve()
    if target==SOURCE or SOURCE in target.parents or target in SOURCE.parents:
        sys.exit("Choose your existing project folder, not the extracted package.")
    if not (target/"app.py").is_file() or not (target/"models.py").is_file() or not (target/".env").is_file():
        sys.exit("Existing project not recognized (app.py, models.py, .env required). No files changed.")
    dbfile=target/"instance"/"volunteerconnect.db"
    if not dbfile.is_file():
        sys.exit("Expected instance/volunteerconnect.db not found. No changes made. See README for a custom database path.")
    if dbfile.is_symlink():
        sys.exit("Database is a symbolic link. Make a separate backup and use manual integration.")
    with sqlite3.connect(str(dbfile)) as conn:
        if conn.execute("PRAGMA integrity_check").fetchone()!=("ok",):
            sys.exit("Database integrity check failed. No files changed.")
        versions=conn.execute("SELECT version_num FROM alembic_version").fetchall()
        if versions not in ([("6a74f469d16d",)],[("a91f3c47b202",)]):
            sys.exit("Unexpected migration revision. No files changed. Ask for help or use the manual instructions.")
    backup=target.parent/(target.name+"_backup_"+datetime.now().strftime("%Y%m%d_%H%M%S_%f"))
    shutil.copytree(target,backup,ignore=shutil.ignore_patterns(*EXCLUDE),symlinks=True)
    # Use SQLite's own backup API as an extra consistent recovery snapshot.
    with sqlite3.connect(str(dbfile)) as src, sqlite3.connect(str(backup/"database_snapshot.db")) as dst:
        src.backup(dst)
    print("Backup created:",backup)
    # Never copy .env, instance/, venv/, static/uploads/, or private files.
    try:
        for filename in SOURCE_FILES:
            file=SOURCE/filename
            if file.is_file(): shutil.copy2(file,target/filename)
        for dirname in SOURCE_DIRS:
            src=SOURCE/dirname
            if not src.is_dir(): continue
            for file in src.rglob("*"):
                if not file.is_file() or any(part in EXCLUDE for part in file.relative_to(SOURCE).parts) or file.suffix==".pyc": continue
                out=target/file.relative_to(SOURCE)
                out.parent.mkdir(parents=True,exist_ok=True)
                shutil.copy2(file,out)
    except Exception:
        print("Copy failed. Your backup is at",backup)
        raise
    print("Upgrade source installed. Your .env, database, virtual environment and uploaded photos were not replaced.")
    print("Run: cd",target)
    print("Then: source venv/bin/activate")
    print("Then: flask --app app db upgrade")
    print("Then: python app.py")
if __name__=="__main__": main()
