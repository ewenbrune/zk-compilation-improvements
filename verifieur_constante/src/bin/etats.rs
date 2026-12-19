//! Affiche l'empreinte de la mémoire à la fin de chaque morceau d'un reçu brut : elle est publique.
use risc0_zkvm::{sha::Digestible, Receipt};

fn main() -> anyhow::Result<()> {
    for chemin in std::env::args().skip(1) {
        let recu: Receipt = bincode::deserialize(&std::fs::read(&chemin)?)?;
        let etats: Vec<String> = recu.inner.composite()?.segments.iter()
            .map(|s| s.claim.post.digest().to_string()[..16].to_string())
            .collect();
        println!("{chemin}: {}", etats.join(" "));
    }
    Ok(())
}
