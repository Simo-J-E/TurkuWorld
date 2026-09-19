#!/bin/sh
set -eu
turku_project_dir=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
turku_editor_path="/Applications/Unity/Hub/Editor/6000.3.10f1/Unity.app/Contents/MacOS/Unity"
if [ ! -x "$turku_editor_path" ]; then
    printf '%s\n' 'Install Unity 6000.3.10f1 using Unity Hub, or open this project through Hub.'
    exit 1
fi
exec "$turku_editor_path" -projectPath "$turku_project_dir" -openfile "$turku_project_dir/Assets/Turku/Scenes/TurkuWorld.unity"
