//! Writes a fake receipt with an invented assembly, to test that verifiers reject it, even with RISC0_DEV_MODE=1.
//! Usage: fake_receipt SOURCE OUTPUT
use risc0_zkvm::{Digest, FakeReceipt, InnerReceipt, Receipt, ReceiptClaim};
use sha2::Digest as _;

fn main() -> anyhow::Result<()> {
    let args: Vec<String> = std::env::args().collect();
    anyhow::ensure!(args.len() == 3, "usage: fake_receipt SOURCE OUTPUT");
    let image_id: Digest = hex::decode(env!("PINNED_IMAGE_ID"))?.as_slice().try_into()?;
    let mut journal = sha2::Sha256::digest(std::fs::read(&args[1])?).to_vec();
    journal.extend(b"INVENTED ASSEMBLY\n");
    let inner = InnerReceipt::Fake(FakeReceipt::new(ReceiptClaim::ok(image_id, journal.clone())));
    std::fs::write(&args[2], bincode::serialize(&Receipt::new(inner, journal))?)?;
    Ok(())
}
