# zk-compilation-improvements

Quatre améliorations de la compilation prouvée de Ron et Monperrus ([arXiv 2602.11887](https://arxiv.org/abs/2602.11887)) : deux que les auteurs signalent en TODO dans leur code, et deux que nous proposons. Elles sont mesurées à partir de [notre réplication](https://github.com/ewenbrune/zk-compilation-replication), incluse ici à une version précise (`replication/`). Travail en cours, non relu par les auteurs.

| Amélioration | Origine | Effet |
|---|---|---|
| 1. Empreinte fixée à la compilation | TODO des auteurs | Vérification : environ 32 s de moins ; compilateur remplacé refusé |
| 2. Aléa en mémoire | TODO des auteurs | Ferme une fuite, intérêt limité ici |
| 3. Réserve mémoire partagée | Nous | Preuve : 13 à 16 s de moins |
| 4. Compression des preuves | Nous, avec RISC Zero | Preuves plus petites et plus vite vérifiées, mais plus longues à créer |

Chaque amélioration est mesurée séparément : le compilateur avec aléa garde les six réserves, et celui à réserve partagée n'a pas l'aléa.

# Améliorations prévues par les auteurs

| TODO des auteurs | Où | Suite donnée |
|---|---|---|
| Calculer l'empreinte du compilateur à la compilation, « to avoid potential vulnerabilities » | `verifier/src/main.rs`, `host/src/main.rs` | Appliqué au vérificateur (partie 1). `host` ne calcule pas d'empreinte : rien à y changer. |
| « introduce entropy into memory image (for zk) » | `guest/main.c` | Appliqué (partie 2) |
| « Send a ReceiptClaim digest to the host » | `platform/platform.h` | Sans objet : texte repris de RISC Zero, pour combiner plusieurs preuves |

## 1. Empreinte fixée à la compilation du vérificateur

En répliquant l'article, nous avons cherché pourquoi la vérification prend environ 49 s, quelle que soit la preuve. La mesure a montré que ce temps vient du calcul de l'empreinte du compilateur. Les auteurs prévoyaient déjà de la fixer, pour la sécurité : leur correctif règle aussi la lenteur.

`verifieur_constante/` est leur vérificateur, où `build.rs` calcule l'empreinte une seule fois. Temps complet du programme, médiane de 5 essais sauf mention (`sorties/todo/mesures.txt`) :

| Preuve | Avant | Après |
|---|---|---|
| crypto_auth, brute | 32,0 s | 0,058 s |
| codecs, brute | 33,7 s | 1,80 s |
| crypto_auth, compressée | 31,7 s (1 essai) | 0,026 s |
| codecs, compressée | 31,8 s (1 essai) | 0,028 s |

Le gain est constant, environ 32 s par vérification, quelle que soit la preuve.

![Temps de vérification avant et après](figures/verification.svg)

**Effet sur la sécurité.** `guest_piege/` est un compilateur piégé **de démonstration** : il fait toujours réussir `crypto_auth_verify`, sans trace dans la source. Un essai par cas, sur `crypto_auth` :

| Cas | Avant | Après |
|---|---|---|
| Tout est honnête | accepté | accepté |
| Source altérée | refusé | refusé |
| Compilateur remplacé sur le disque, avec une preuve faite avec lui | **accepté** | refusé |
| Preuve du compilateur piégé, disque intact | refusé | refusé |

Même résultat avec des preuves compressées (un essai par cas, `sorties/todo/attaques_compressees.txt`) : le compilateur remplacé est accepté avant, refusé après. La compression réduit la preuve sans changer ce qu'elle affirme : elle ne bloque pas cette attaque, seule l'empreinte fixée le fait. Le compilateur remplacé n'a été testé que sur `crypto_auth`.

## 2. Aléa dans la mémoire du compilateur

Une preuve brute publie l'empreinte de la mémoire à la fin de chaque morceau. Sans aléa, elle ne dépend que de la source et du compilateur : on peut s'en servir pour tester une source devinée. RISC Zero ajoute donc 128 bits d'aléa au démarrage des programmes Rust ; le compilateur des auteurs, écrit en C, ne le faisait pas.

`guest_alea/` ajoute 256 bits, avec `sys_rand`, à l'endroit du TODO. Mesures : `sorties/alea/mesures.txt`.

| Contrôle | Sans aléa | Avec aléa |
|---|---|---|
| Empreinte après le 1er morceau, deux preuves de `crypto_auth` | identiques | différentes |
| Assembleur | référence | identique pour les 52 programmes |
| Temps de preuve de `crypto_auth`, médiane de 3 | 21,0 s | 21,1 s |
| Cycles utiles | 699 155 | 699 234 |

L'empreinte après le dernier morceau est la même dans tous les cas, même d'un compilateur à l'autre : elle ne dépend pas de la source.

**Intérêt limité ici.** Le journal publie aussi le SHA-256 de la source, sans sel, et l'assembleur complet : une source devinée peut toujours être testée. C'est voulu, puisque la preuve doit dire quelle source a donné quel assembleur. L'aléa ferme une fuite, il ne rend pas la source secrète.

Ce compilateur a sa propre empreinte (`da495ac0…`) : les anciennes preuves ne valent pas pour lui.

# Améliorations que nous proposons

## 3. Réserve mémoire partagée

Les six fichiers `.c` du compilateur reçoivent chacun une réserve de 32 Mo, déclarée `static` dans `chibicc.h`. Les auteurs l'indiquent comme un choix volontaire. Or RISC Zero hache toute la mémoire déclarée, même vide.

`guest_partage/` : une réserve de 32 Mo au lieu de six, soit 35 Mo à hacher au lieu de 202. L'assembleur reste identique pour les 52 fichiers. L'empreinte passe de 17 s à 3 s. Temps de preuve, 5 tours alternés (`sorties/repetitions/mesures.csv`) :

| Fichier | Morceaux | Avant, médiane [min ; max] | Après, médiane [min ; max] |
|---|---|---|---|
| cbc_enc | 1 | 20,3 s [19,4 ; 20,4] | 4,3 s [4,2 ; 4,5] |
| crypto_auth | 2 | 22,4 s [20,5 ; 23,2] | 6,6 s [6,0 ; 6,7] |
| stream_xsalsa20 | 4 | 24,5 s [22,6 ; 25,3] | 8,8 s [8,7 ; 9,7] |
| crypto_box_easy | 8 | 30,2 s [28,3 ; 30,9] | 14,7 s [14,4 ; 14,8] |
| ecx_s390x | 19 | 44,1 s [42,3 ; 44,9] | 29,3 s [28,9 ; 33,1] |
| codecs | 64 | 103,5 s [101,5 ; 104,9] | 90,6 s [89,5 ; 98,1] |

Le gain est à peu près fixe, de 13 à 16 s par preuve : il compte surtout pour les petits fichiers.

![Temps de preuve avant et après](figures/preuve.svg)

## 4. Compression des preuves

Fonction fournie par RISC Zero (reçu `succinct`), que l'article et son code n'utilisent pas.

Temps ajouté : médiane de 5 tours. Taille et vérification seule : `replication/sorties/campagne_cuda*/resultats.csv`.

| Fichier | Morceaux | Temps ajouté | Taille | Vérification seule |
|---|---|---|---|---|
| cbc_enc | 1 | 0,9 s | 221 → 223 ko | 11,2 → 11,2 ms |
| crypto_auth | 2 | 2,0 s | 542 → 229 ko | 25,9 → 11,1 ms |
| stream_xsalsa20 | 4 | 4,2 s | 1 073 → 236 ko | 50,6 → 11,0 ms |
| crypto_box_easy | 8 | 8,8 s | 2 172 → 250 ko | 104 → 11,6 ms |
| ecx_s390x | 19 | 21,0 s | 5 151 → 292 ko | 252 → 11,5 ms |
| codecs | 64 | 70,3 s | 17 460 → 536 ko | 832 → 11,5 ms |

Les quatre falsifications de l'article (compilateur, source, sortie, rejeu) sont refusées sur les 52 programmes, en brut comme en compressé.

Inutile pour un seul morceau, de plus en plus utile ensuite. La taille restante vient surtout d'une part fixe, plus l'assembleur contenu dans le reçu.

![Effet de la compression sur les 52 programmes](figures/compression.svg)

# Limites

- Une seule machine : Ryzen 9 8940HX, RTX 5070 Laptop (8 Go), RISC Zero 3.2.0.
- L'empreinte fixée déplace la confiance vers le binaire du vérificateur et vers le compilateur présent quand on le construit.
- La réserve partagée donne 32 Mo en tout au lieu de 32 Mo par fichier source : un très gros programme pourrait la remplir, et le compilateur s'arrêterait.
- Chaque version du compilateur a sa propre empreinte : les anciennes preuves ne valent pas pour la nouvelle.
- L'aléa est fourni par la machine qui prouve : c'est à elle de protéger son secret.

# Refaire les mesures

    git clone --recurse-submodules https://github.com/ewenbrune/zk-compilation-improvements
    cargo build --manifest-path replication/Cargo.toml -p verifier
    cargo build -p verifier-constante
    python3 scripts/repeter.py        # carte NVIDIA, environ 45 min
    python3 scripts/mesurer_todo.py   # environ 8 min
    python3 scripts/figures.py        # graphiques de figures/, quelques secondes
    cargo run -p verifier-constante --bin etats -- PREUVE...   # empreintes mémoire d'une preuve brute

Il faut aussi l'environnement décrit dans `replication/README.md`, et des preuves : les scripts lisent `PREUVES` (par défaut `replication/sorties/campagne_cuda`) et `sorties/todo/piege.crypto_auth.brut`. Trop lourdes pour Git, elles se recalculent avec l'outil de la réplication.

`guest_alea/`, `guest_partage/`, `guest_piege/` et `verifieur_constante/` sont adaptés de [cosmic-turtle](https://github.com/ASSERT-KTH/cosmic-turtle), licence MIT (`LICENSE-cosmic-turtle`).
