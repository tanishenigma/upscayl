# Source from anywhere: . blood/env.sh   (override BLOOD_HOME / WGPU_PREFIX first if needed)
_blood_dir="$(cd "$(dirname "${BASH_SOURCE:-$0}")" && pwd)"
export BLOOD_HOME="${BLOOD_HOME:-$HOME/.local/opt/blood-0.0.28}"
export WGPU_PREFIX="${WGPU_PREFIX:-$HOME/.local/opt/wgpu-native-29.0.1.1}"
export PATH="$BLOOD_HOME:$PATH"
export BLOOD_CC="$_blood_dir/wgpu-clang"
unset _blood_dir
