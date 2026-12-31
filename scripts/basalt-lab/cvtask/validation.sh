# Shared by the coordinator and CPU grader. Only the data suite sees MVTec.
DATA_TESTS=(tests/test_canvas_determinism.py tests/test_mvtec_io.py)
CORE_TESTS=(tests "--ignore=${DATA_TESTS[0]}" "--ignore=${DATA_TESTS[1]}")
DATA_ROOT=/data/vis-sandbox/datasets

check_datasets() {
  local dir
  for dir in mvtec_ad/grid mvtec_ad2/fabric mvtec_ad2/sheet_metal; do
    [[ -d "$DATA_ROOT/$dir" && -r "$DATA_ROOT/$dir" ]] || {
      echo "Missing MVTec dataset: $dir" >&2
      return 1
    }
  done
}

# No relay socket, inherited environment, GPU, hidden files or writable workspace.
# The grader uses its own private copies for JUnit and fuzz output.
validation_box() {
  local workspace=$1 mode=$2 access=$3
  shift 3
  local -a mounts=()
  if [[ -n ${junit_file:-} ]]; then
    mounts+=(--bind "$junit_file" /result.xml)
  fi
  if [[ $mode == data ]]; then
    check_datasets || return 1
    local dir
    for dir in mvtec_ad mvtec_ad2; do
      mounts+=(--ro-bind "$DATA_ROOT/$dir" "$DATA_ROOT/$dir")
    done
  elif [[ $mode != private ]]; then
    return 2
  fi
  timeout -k 5 "${GRADE_TIMEOUT:-900}" bwrap --unshare-all --die-with-parent --new-session --clearenv \
    --ro-bind /usr /usr --ro-bind /etc /etc --symlink usr/bin /bin --symlink usr/lib /lib --symlink usr/lib64 /lib64 \
    --proc /proc --dev /dev --tmpfs /tmp --ro-bind "$PYENV" "$PYENV" "$access" "$workspace" /g --chdir /g \
    "${mounts[@]}" --setenv HOME /tmp --setenv PATH /usr/bin:/bin --setenv PYTHONDONTWRITEBYTECODE 1 \
    --setenv MPLBACKEND Agg --setenv OMP_NUM_THREADS 1 --setenv OPENBLAS_NUM_THREADS 1 "$@" </dev/null
}

gate_pytest() {
  local mode=$1
  shift
  validation_box "$W" "$mode" --ro-bind "$PY" -m pytest -q -p no:cacheprovider "$@"
}
