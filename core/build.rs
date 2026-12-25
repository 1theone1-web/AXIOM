use std::{env, process::Command};
fn main() {
    let dir = env::var("OUT_DIR").unwrap();
    println!("cargo:rerun-if-changed=engines.cpp");
    assert!(Command::new("g++")
        .args([
            "-std=c++17",
            "-DBT_USE_DOUBLE_PRECISION",
            "-I/usr/include/bullet",
            "-O2",
            "-c",
            "engines.cpp",
            "-o",
            &format!("{dir}/engines.o")
        ])
        .status()
        .unwrap()
        .success());
    println!("cargo:rustc-link-arg={dir}/engines.o");
    for lib in [
        "BulletDynamics",
        "BulletCollision",
        "LinearMath",
        "ginac",
        "cln",
        "stdc++",
    ] {
        println!("cargo:rustc-link-arg=-l{lib}");
    }
}
