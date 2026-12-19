//! Applique le TODO des auteurs : l'empreinte du compilateur est calculée ici, une fois, et devient une constante.
use risc0_binfmt::ProgramBinary;
use risc0_zkos_v1compat::V1COMPAT_ELF;

fn main() {
    let guest = concat!(env!("CARGO_MANIFEST_DIR"), "/../replication/guest/out/main");
    println!("cargo:rerun-if-changed={guest}");
    let elf = std::fs::read(guest).expect("compiler d'abord le guest");
    let id = risc0_zkvm::compute_image_id(&ProgramBinary::new(&elf, V1COMPAT_ELF).encode()).unwrap();
    println!("cargo:rustc-env=EMPREINTE={id}");
}
