cd ~/zk-chibicc/replique; export LD_LIBRARY_PATH=/usr/lib/wsl/lib
head -1 sorties/campagne_cuda/resultats.csv; grep '^codecs,' sorties/campagne_cuda/resultats.csv
python3 - <<'P'
import csv,collections
for d in ("campagne_cuda","campagne_cuda_openssl"):
    L=[l for l in csv.DictReader(open(f"sorties/{d}/resultats.csv")) if l["preuve_s"]]
    print(d,len(L),{c:dict(collections.Counter(l[c] for l in L)) for c in "temoin compilateur source sortie rejeu court_rejets".split()})
P
T=$(mktemp -d); C=~/.cache/zk-chibicc-cuda/release/outil; S=~/zk-chibicc/cosmic-turtle/libsodium-programs
GUEST=guest_piege/out/main $C compresser sorties/todo/piege.crypto_auth.brut $T/piege.court
essai() { # version, guest sur disque, source, recu, libelle
  d=$(mktemp -d -p $T); ln -s ~/zk-chibicc/replique/$2 $d/guest
  if r=$(cd $d; VC_INPUT=$3 VC_RECEIPT=$4 VC_ASSEMBLY=a.s ~/.cache/zk-chibicc/debug/$1 2>&1); then e=ACCEPTE; else e=refuse; fi
  echo "$1 | $5 | $e | $(echo "$r" | tail -1 | cut -c1-70)"; }
A=$S/crypto_auth.c; K=$S/codecs.c; H=$PWD/sorties/campagne_cuda
X=$T/codecs_altere.c; { cat $K; echo "int ajout;"; } > $X
for v in verifier verifier-constante; do
  essai $v guest_piege $A $T/piege.court "compilateur remplace, preuve compressee" &
  essai $v guest $A $T/piege.court "preuve piegee compressee, disque intact" &
  wait
  essai $v guest $K $H/codecs.court "codecs compresse honnete" &
  essai $v guest $X $H/codecs.court "codecs compresse, source alteree" &
  wait
done; rm -rf "$T"
