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
    let double_libs = Command::new("g++")
        .arg("-print-file-name=libBulletDynamics-float64.so")
        .output()
        .expect("g++");
    let suffix =
        if std::path::Path::new(String::from_utf8_lossy(&double_libs.stdout).trim()).is_file() {
            "-float64"
        } else {
            ""
        };
    for lib in ["BulletDynamics", "BulletCollision", "LinearMath"] {
        println!("cargo:rustc-link-arg=-l{lib}{suffix}");
    }
    for lib in ["ginac", "cln", "stdc++"] {
        println!("cargo:rustc-link-arg=-l{lib}");
    }
}
