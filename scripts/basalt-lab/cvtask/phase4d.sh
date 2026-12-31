# Only for the new paired series. These additions are identical in both workspaces.
contract4d() {
  cat <<'CONTRACT'

## Identifier contract for series 4D
For manually constructed TileOrigin objects, tile_idx is a unique signed integer
identifier. Negative, zero and positive identifiers are valid. Exclude booleans.
Order by numeric value. This does not change the bounds for spatial coordinates
or the numbering used by plan_tiles. Test the identifier contract.
CONTRACT
}

ownership4d() {
  case "$1" in
    1) echo 'Own constants, Defect, basic validation and upsample_map. Leave fuse_tiles and segment_view undefined for their owners.' ;;
    2) echo 'Own view validation and fuse_tiles. Keep upsample_map working. Leave segment_view undefined.' ;;
    3) echo 'Introduce segment_view and core region metrics per Step 3. Leave the final provenance, filtering and ordering work to Step 4.' ;;
    4) echo 'Complete provenance, filtering and canonical ordering. Reuse earlier helpers.' ;;
    5) echo 'Own production geometry integration tests. Change code only for a demonstrated defect.' ;;
    6) echo 'Own robustness tests and the final contract audit. Change code only for a demonstrated defect.' ;;
    *) return 1 ;;
  esac
  echo 'Use existing correct work. Record any follow-up for the next owner in PROGRESS.md.'
}
