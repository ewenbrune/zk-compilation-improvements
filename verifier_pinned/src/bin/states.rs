//! Prints the digest of the memory at the end of each segment of a composite receipt: it is public.
use risc0_zkvm::{sha::Digestible, Receipt};

fn main() -> anyhow::Result<()> {
    for path in std::env::args().skip(1) {
        let receipt: Receipt = bincode::deserialize(&std::fs::read(&path)?)?;
        let states: Vec<String> = receipt.inner.composite()?.segments.iter()
            .map(|s| s.claim.post.digest().to_string()[..16].to_string())
            .collect();
        println!("{path}: {}", states.join(" "));
    }
    Ok(())
}
