# Loaded by interactive mksh through ENV. Avoid recursion in sub-shells.
unset ENV
base="$HOME/../app/native"
export PATH="$base/root/bin:/bin:/usr/bin:$PATH"
"$base/root/bin/mksh" "$base/claudeberry.sh"
printf 'Back in the local shell. Run sh ../app/native/claudeberry.sh to return.\n'
