#!/usr/bin/env bash
# Release my-kde in two steps, the same way every time.
#
#   tools/release.sh prepare 2.4.5          checks, previews, version, changelog date, private scan;
#                                           stages everything and stops before committing
#   tools/release.sh publish 2.4.5 "Title"  commit "Release 2.4.5: Title", tag v2.4.5, push main and
#                                           the tag, GitHub release with the changelog's section
#   tools/release.sh scan                   only the private scan of what is staged
#
# The two steps are apart on purpose: committing and pushing are asked for each time, so `prepare`
# shows what would ship and `publish` runs only once that was agreed. Nothing here adds an author
# trailer or a tool's signature to the commit or the release.
#
# The private scan looks for this machine's own traces (home folder, user name, host name, private
# network addresses, e-mail addresses) and for every regular expression in
# ${XDG_CONFIG_HOME:-~/.config}/my-kde/private-patterns, one per line: words that must never reach
# the public repository but cannot be written in it either.
set -euo pipefail

cd "$(dirname "$0")/.."
ROOT="$PWD"
PALETTE="palette/my-kde.json"
CHANGELOG="CHANGELOG.md"
PATTERNS="${XDG_CONFIG_HOME:-$HOME/.config}/my-kde/private-patterns"

say()  { printf '==> %s\n' "$*"; }
die()  { printf 'release: %s\n' "$*" >&2; exit 1; }

usage() {
    sed -n '2,9p' "$0" | sed 's/^# \{0,1\}//'
    exit 2
}

check_version() {
    [[ "${1:-}" =~ ^[0-9]+\.[0-9]+\.[0-9]+$ ]] || die "a version like 2.4.5 is needed, not '${1:-}'"
}

current_version() {
    python3 -c 'import json,sys; print(json.load(open(sys.argv[1]))["version"])' "$PALETTE"
}

# the changelog's section for one version, without its heading
section() {
    awk -v v="$1" '$0 == "## [" v "]" || index($0, "## [" v "] ") == 1 {f=1; next} /^## \[/ {if (f) exit} f' "$CHANGELOG"
}

private_scan() {
    local re=() p found=0
    re+=("$(printf '%s' "$HOME" | sed 's/[][\.*^$]/\\&/g')")
    [[ ${#USER} -ge 3 ]] && re+=("$USER")
    p="$(hostname -s 2>/dev/null || true)"; [[ ${#p} -ge 3 && "$p" != localhost* && "$p" != fedora ]] && re+=("$p")
    re+=('(^|[^0-9.])10\.[0-9]{1,3}\.[0-9]{1,3}\.[0-9]{1,3}' '192\.168\.[0-9]{1,3}\.[0-9]{1,3}'
         '172\.(1[6-9]|2[0-9]|3[01])\.[0-9]{1,3}\.[0-9]{1,3}'
         '[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}')
    if [[ -r "$PATTERNS" ]]; then
        while IFS= read -r p; do [[ -n "$p" && "$p" != \#* ]] && re+=("$p"); done < "$PATTERNS"
    else
        say "no $PATTERNS: only the machine's own traces are scanned"
    fi
    # only added lines count, without the diff's "+" (it read as an address's first character:
    # "+@functools.lru_cache"); e-mail addresses of the licence and of noreply are not private
    local added; added="$(git diff --cached -U0 | grep -a '^+' | grep -a -v '^+++' | sed 's/^+//' \
        | grep -a -v -i -E 'noreply|@gnu\.org|@fsf\.org|users\.noreply\.github\.com' || true)"
    for p in "${re[@]}"; do
        if grep -a -i -E -q -- "$p" <<<"$added"; then
            printf 'release: private match: %s\n' "$(grep -a -i -E -o -- "$p" <<<"$added" | head -1)" >&2
            found=1
        fi
    done
    (( found == 0 )) || die "the staged change carries something private; nothing was committed"
    say "private scan clean (${#re[@]} patterns)"
}

prepare() {
    local v="$1" today
    check_version "$v"
    [[ "$(git rev-parse --abbrev-ref HEAD)" == main ]] || die "not on main"
    git rev-parse -q --verify "refs/tags/v$v" >/dev/null && die "v$v is already tagged"
    # run again after a late change, prepare redoes the checks and keeps the version and date it set
    local again=0
    [[ "$(current_version)" == "$v" ]] && grep -q "^## \[$v\]" "$CHANGELOG" && again=1
    if (( again )); then
        say "$v was prepared before: checks and scan again; new lines go in its own section"
        [[ -z "$(section Unreleased | grep -v '^[[:space:]]*$' || true)" ]] \
            || die "the Unreleased section has lines again: move them into [$v] or prepare a new version"
    else
        [[ -n "$(section Unreleased | grep -v '^[[:space:]]*$' || true)" ]] || die "the changelog's Unreleased section is empty"
    fi

    say "ion: check every drawing and its measurements"
    python3 tools/ion.py check
    say "ion: draw the README's previews again"
    python3 tools/ion.py preview >/dev/null
    if (( ! again )); then
        say "version $(current_version) -> $v"
        python3 - "$PALETTE" "$v" <<'EOF'
import json, re, sys
path, v = sys.argv[1], sys.argv[2]
s = open(path).read()
new, n = re.subn(r'("version":\s*")[^"]*(")', r'\g<1>%s\g<2>' % v, s, count=1)
assert n == 1, "no version in the palette"
open(path, "w").write(new)
assert json.load(open(path))["version"] == v
EOF
        today="$(date +%F)"
        say "changelog: Unreleased -> [$v] - $today"
        sed -i "0,/^## \[Unreleased\]\$/s//## [Unreleased]\n\n## [$v] - $today/" "$CHANGELOG"
    fi

    # from an empty build/, as CI and a fresh clone: 2.8.0 passed here on an old build/ and failed there
    say "static checks, from an empty build/"
    rm -rf "$ROOT/build"
    python3 tools/check.py
    bash -n install.sh
    if command -v shellcheck >/dev/null; then shellcheck --severity=warning install.sh; fi   # as CI does
    if command -v plasmashell >/dev/null; then
        ./install.sh --doctor >/dev/null 2>&1 && say "doctor: the installed theme is whole" \
            || say "doctor reported findings on this machine (./install.sh --doctor); not part of the repository"
    fi

    # after check.py: its whole build starts from an empty build/, which took the sheets with it
    say "ion: every icon on every ground of both variants, to look at (docs/DESIGN.md §9, Icons)"
    python3 tools/ion.py grounds >/dev/null
    say "      look at build/ion-grounds/*.png, and at the bar and the Control Center live in both variants"

    git add -A
    private_scan
    say "staged:"
    git diff --cached --stat | tail -n 25
    printf '\n--- release notes for %s ---\n' "$v"
    section "$v"
    printf -- '---\nnext: tools/release.sh publish %s "<title>"\n' "$v"
}

publish() {
    local v="$1" title="${2:-}" notes
    check_version "$v"
    [[ -n "$title" ]] || die "a title is needed: tools/release.sh publish $v \"What changed\""
    [[ "$(current_version)" == "$v" ]] || die "the palette says $(current_version): run prepare $v first"
    notes="$(section "$v")"
    [[ -n "$(grep -v '^[[:space:]]*$' <<<"$notes" || true)" ]] || die "the changelog has no section for $v"
    git rev-parse -q --verify "refs/tags/v$v" >/dev/null && die "v$v is already tagged"
    git diff --quiet || die "there are unstaged changes: run prepare again so they are checked"
    command -v gh >/dev/null || die "gh (GitHub CLI) is needed for the release"
    private_scan

    git commit -q -F - <<EOF
Release $v: $title

$notes
EOF
    say "committed $(git log --oneline -1)"
    git tag -a "v$v" -m "my-kde $v"
    git push -q origin main
    git push -q origin "v$v"
    say "pushed main and v$v"
    gh release create "v$v" --title "my-kde $v" --notes "$notes"
    # the release is done only when CI says so (2.8.0 stood red and nobody looked)
    local id="" i
    for i in 1 2 3 4 5 6 7 8 9 10; do
        id="$(gh run list --commit "$(git rev-parse HEAD)" --limit 1 --json databaseId --jq '.[0].databaseId' 2>/dev/null || true)"
        [[ -n "$id" ]] && break
        sleep 3
    done
    if [[ -z "$id" ]]; then say "warning: no CI run found for this commit; look at the Actions page"
    elif gh run watch "$id" --exit-status >/dev/null 2>&1; then say "CI is green"
    else say "CI FAILED: gh run view $id --log-failed"; return 1; fi
    [[ -z "$(git status --porcelain)" ]] || say "warning: the working tree is not clean after the release"
}

case "${1:-}" in
    prepare) shift; prepare "$@" ;;
    publish) shift; publish "$@" ;;
    scan)    private_scan ;;
    *) usage ;;
esac
