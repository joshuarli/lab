use std::env;
use std::path::PathBuf;
use std::process::Command;

fn main() {
    println!("cargo:rerun-if-changed=stencils.c");
    let out_dir = PathBuf::from(env::var("OUT_DIR").unwrap());
    let obj = out_dir.join("stencils.o");
    let lib = out_dir.join("libstencils.a");

    let status = Command::new("gcc")
        .args(["-O2", "-fPIC", "-c", "stencils.c", "-o"])
        .arg(&obj)
        .status()
        .expect("gcc must be installed");
    assert!(status.success(), "gcc failed to compile stencils.c");

    let status = Command::new("ar")
        .args(["rcs"])
        .arg(&lib)
        .arg(&obj)
        .status()
        .expect("ar must be installed");
    assert!(status.success(), "ar failed to archive libstencils.a");

    println!("cargo:rustc-link-search=native={}", out_dir.display());
    println!("cargo:rustc-link-lib=static=stencils");
}
