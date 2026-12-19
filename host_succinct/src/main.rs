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

use risc0_binfmt::ProgramBinary;
use risc0_zkos_v1compat::V1COMPAT_ELF;
use risc0_zkvm::{default_prover, ExecutorEnv, ProverOpts};

fn main() -> anyhow::Result<()> {
    // Load built gcc program and compute it's image ID.
    // TODO have the image ID be calculated at compile time, to avoid potential vulnerabilities
    let guest_elf = fs::read("./guest/out/main")?;
    let program_binary = ProgramBinary::new(&guest_elf, V1COMPAT_ELF);
    let consensus_elf = program_binary.encode();

    let input_path = std::env::var("VC_INPUT").unwrap_or_else(|_| "./input/main.c".into());
    let receipt_path = std::env::var("VC_RECEIPT").unwrap_or_else(|_| "out/receipt.bin".into());

    // Read program source from file
    let program_source = fs::read_to_string(&input_path)?;
    let bytes_i8: Vec<i8> = program_source.as_bytes().iter().map(|&b| b as i8).collect();

    let env = ExecutorEnv::builder()
        .write_slice(&bytes_i8)
        .build()
        .unwrap();
    let prover = default_prover();

    // Produce a receipt by proving the specified ELF binary.
    // `succinct` compresses the proof; `prove` alone would produce a composite receipt.
    let receipt = prover.prove_with_opts(env, &consensus_elf, &ProverOpts::succinct())?.receipt;

    // Save the receipt to a file for offline verification
    let receipt_bytes = bincode::serialize(&receipt)?;
    if let Some(parent) = Path::new(&receipt_path).parent() {
        if !parent.as_os_str().is_empty() {
            fs::create_dir_all(parent)?;
        }
    }
    fs::write(&receipt_path, receipt_bytes)?;

    println!("input: {input_path}");
    println!("receipt: {receipt_path}");

    Ok(())
}
