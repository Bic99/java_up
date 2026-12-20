#!/usr/bin/env bash
# Build the legacy JAligner core on a modern JDK.
#
# WHY THIS EXISTS: a plain build fails. ClipboardHandlerJNLP and
# FileChooserJNLP import javax.jnlp (Java Web Start), which was removed from
# the JDK. And jaligner.matrix.MatrixLoader -- a core class -- imports
# jaligner.ui.filechooser.NamedInputStream, so the core cannot be compiled
# alone either. This script compiles the non-UI classes plus that one file,
# then builds a small driver that calls SmithWatermanGotoh.align() directly.
#
# Verified working on OpenJDK with the source at
# github.com/ahmedmoustafa/JAligner.
#
# Usage: ./harness/build_legacy.sh [path-to-source]   (default: legacy)
set -euo pipefail

# Java on Windows expects ';' between classpath entries, not ':' -- even inside
# Git Bash, because the JVM is a native Windows binary and ':' collides with
# drive letters. Detect and use the right one.
case "$(uname -s)" in
  MINGW*|MSYS*|CYGWIN*) CPSEP=';' ;;
  *)                    CPSEP=':' ;;
esac

SRC="${1:-legacy}"
OUT="build/legacy-classes"
DRV="build/driver"

[ -d "$SRC/src/jaligner" ] || {
  echo "ERROR: no jaligner source at $SRC/src/jaligner" >&2
  echo "  git clone --depth 1 https://github.com/ahmedmoustafa/JAligner.git $SRC" >&2
  exit 1
}

rm -rf "$OUT" "$DRV"; mkdir -p "$OUT" "$DRV"

# Non-UI classes, minus the self-tests (their MatrixLoader.load calls are
# ambiguous under a modern javac), plus the one UI file the core needs.
find "$SRC/src" -name '*.java' | grep -v '/ui/' | grep -v '/test/' > build/srcs.txt
echo "$SRC/src/jaligner/ui/filechooser/NamedInputStream.java" >> build/srcs.txt

echo "Compiling $(wc -l < build/srcs.txt) core classes..."
javac -nowarn -d "$OUT" @build/srcs.txt

# The scoring matrices are resources loaded from the classpath.
cp -r "$SRC/src/jaligner/matrix/matrices" "$OUT/jaligner/matrix/"

# Driver: prints a stable, parseable record instead of the jar's formatted
# report, so harness/compare.py has something unambiguous to read.
cat > "$DRV/Drive.java" <<'JAVA'
import jaligner.*;
import jaligner.matrix.*;
import jaligner.util.SequenceParser;
import java.io.File;

public class Drive {
    public static void main(String[] a) throws Exception {
        Sequence s1 = SequenceParser.parse(new File(a[0]));
        Sequence s2 = SequenceParser.parse(new File(a[1]));
        Matrix m = MatrixLoader.load(a[2]);
        Alignment al = SmithWatermanGotoh.align(s1, s2, m,
            Float.parseFloat(a[3]), Float.parseFloat(a[4]));
        System.out.println("SCORE=" + al.getScore());
        System.out.println("IDENTITY=" + al.getIdentity());
        System.out.println("GAPS=" + al.getGaps());
        System.out.println("LEN=" + al.getSequence1().length);
        System.out.println("A1=" + new String(al.getSequence1()));
        System.out.println("A2=" + new String(al.getSequence2()));
    }
}
JAVA
javac -nowarn -cp "$OUT" -d "$DRV" "$DRV/Drive.java"

# Record the separator so other scripts and agents use the same one.
printf '%s' "$CPSEP" > build/classpath-separator.txt

( cd "$SRC" && git rev-parse HEAD 2>/dev/null || echo "unknown" ) > build/legacy-commit.txt

cat <<MSG

Built. Provenance: build/legacy-commit.txt

Run one alignment (classpath separator for this platform is already applied):
  java -cp "$OUT$CPSEP$DRV" Drive corpus/identical/a.fasta corpus/identical/b.fasta BLOSUM62 10.0 0.5

Note: 'java -jar jaligner.jar' with NO arguments opens a Swing window, it does
not print usage. The real CLI is five positional arguments:
  <seq1> <seq2> <matrix> <open> <extend>
confirmed in src/jaligner/ui/AlignCommandLine.java.
MSG
