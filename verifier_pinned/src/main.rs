// Copyright 2024 RISC Zero, Inc.
//
// Licensed under the Apache License, Version 2.0 (the "License");
// you may not use this file except in compliance with the License.
// You may obtain a copy of the License at
//
//     http://www.apache.org/licenses/LICENSE-2.0
//
// Unless required by applicable law or agreed to in writing, software
// distributed under the License is distributed on an "AS IS" BASIS,
// WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
// See the License for the specific language governing permissions and
// limitations under the License.

use std::{fs, path::Path};

use risc0_zkvm::Receipt;
use sha2::{Digest, Sha256};

fn main() -> anyhow::Result<()> {
    let input_path = std::env::var("VC_INPUT").unwrap_or_else(|_| "./input/main.c".into());
    let receipt_path = std::env::var("VC_RECEIPT").unwrap_or_else(|_| "out/receipt.bin".into());
    let assembly_path = std::env::var("VC_ASSEMBLY").unwrap_or_else(|_| "program.s".into());


    // Image ID of the compiler, pinned by build.rs.
    let consensus_id: risc0_zkvm::Digest = hex::decode(env!("PINNED_IMAGE_ID"))?.as_slice().try_into()?;

    // Read receipt from file and verify it
    let receipt_bytes_1 = fs::read(&receipt_path)?;
    let receipt_1: Receipt = bincode::deserialize(&receipt_bytes_1)?;

    // Extract the journal bytes
    let journal_bytes: Vec<u8> = receipt_1.journal.bytes;

    // First 32 bytes should be the SHA-256 hash of the input
    if journal_bytes.len() < 32 {
        anyhow::bail!("Journal too short to contain input hash");
    }
    let (committed_hash, remainder) = journal_bytes.split_at(32);

    // Read the input file and compute its hash independently
    let input_bytes = fs::read(&input_path)?;
    let mut hasher = Sha256::new();
    hasher.update(&input_bytes);
    let computed_hash = hasher.finalize();

    // Compare the hashes
    println!("Committed hash: {}", hex::encode(committed_hash));
    println!("Computed hash:  {}", hex::encode(&computed_hash));

    if committed_hash == computed_hash.as_slice() {
        println!("✓ Input hash verification PASSED");
    } else {
        anyhow::bail!("✗ Input hash verification FAILED - hashes do not match!");
    }

    // Read receipt from file and verify it
    let receipt_bytes = fs::read(&receipt_path)?;
    let receipt: Receipt = bincode::deserialize(&receipt_bytes)?;
    println!("{:?}", receipt.claim()?.value()?.input.value());
    receipt.verify(consensus_id)?;

    println!("receipt verified, writing output to {assembly_path}");

    let remainder_str = String::from_utf8_lossy(remainder);
    if let Some(parent) = Path::new(&assembly_path).parent() {
        if !parent.as_os_str().is_empty() {
            fs::create_dir_all(parent)?;
        }
    }
    fs::write(&assembly_path, remainder_str.as_bytes())?;

    Ok(())
}
