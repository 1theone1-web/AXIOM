use std::{env, process::Command};
fn main() {
    let dir = env::var("OUT_DIR").unwrap();
    println!("cargo:rerun-if-changed=engines.cpp");
    println!("cargo:rerun-if-changed=audit/interval.c");
    println!("cargo:rerun-if-env-changed=AXIOM_REQUIRE_ARB");
    let mut cc = Command::new("gcc");
    cc.args([
        "-O2",
        "audit/interval.c",
        "-o",
        &format!("{dir}/interval-arb"),
    ]);
    if !std::path::Path::new("/usr/include/flint/arb.h").is_file() {
        cc.arg("-lflint-arb");
    }
    if cc.arg("-lflint").status().is_ok_and(|s| s.success()) {
        println!("cargo:rustc-env=AXIOM_ARB_PATH={dir}/interval-arb");
    } else if env::var_os("AXIOM_REQUIRE_ARB").is_some() {
        panic!("Install FLINT/Arb development headers and libraries");
    } else {
        println!("cargo:warning=Arb unavailable; interval_verify will report INCONCLUSIVE");
    }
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
