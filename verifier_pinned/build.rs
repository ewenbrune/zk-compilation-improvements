//! Applies the authors' TODO: the compiler's image ID is computed here, once, and becomes a constant.
use risc0_binfmt::ProgramBinary;
use risc0_zkos_v1compat::V1COMPAT_ELF;

fn main() {
    let guest = concat!(env!("CARGO_MANIFEST_DIR"), "/../replication/guest/out/main");
    println!("cargo:rerun-if-changed={guest}");
    let elf = std::fs::read(guest).expect("compile the guest first");
    let id = risc0_zkvm::compute_image_id(&ProgramBinary::new(&elf, V1COMPAT_ELF).encode()).unwrap();
    println!("cargo:rustc-env=PINNED_IMAGE_ID={id}");
}
