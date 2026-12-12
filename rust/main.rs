use std::env;
use std::fs;
use torquez::{run_cycle, torque_curve, Design};

const VERSION: &str = env!("CARGO_PKG_VERSION");

fn flag(args: &[String], name: &str) -> Option<String> {
    args.iter().position(|a| a == name).and_then(|i| args.get(i + 1).cloned())
}

fn main() {
    let args: Vec<String> = env::args().skip(1).collect();
    if args.is_empty() || args[0] == "-h" || args[0] == "--help" {
        println!("torquez {VERSION} — see, understand and design every part of a car\n\nusage:\n  torquez engine [file.torquez] [--step 500] [--json]\n  torquez cycle [file.torquez] [--rpm 3000]\n  torquez -v\n\nThe full desktop application is the Python package: pip install torquez");
        return;
    }
    if ["-v", "-V", "--version", "--Version", "version"].contains(&args[0].as_str()) {
        println!("torquez {VERSION}");
        return;
    }
    let design = match args.get(1).filter(|a| !a.starts_with("--")) {
        Some(path) => Design::from_json(&fs::read_to_string(path).expect("cannot read design file")).expect("bad design file"),
        None => Design::default(),
    };
    match args[0].as_str() {
        "engine" => {
            let step: f64 = flag(&args, "--step").and_then(|s| s.parse().ok()).unwrap_or(500.0);
            let curve = torque_curve(&design, step);
            if args.iter().any(|a| a == "--json") {
                let rows: Vec<String> = curve.iter().map(|c| format!(
                    "{{\"rpm\": {}, \"torque\": {:.9}, \"power\": {:.9}, \"ve\": {:.9}}}", c.rpm, c.torque, c.power / 1000.0, c.ve)).collect();
                println!("[{}]", rows.join(", "));
            } else {
                println!("   rpm      Nm      kW   BMEP    VE%   BSFC  knock");
                for c in &curve {
                    println!("{:6.0} {:7.1} {:7.1} {:6.2} {:6.1} {:6.0} {:6.2}", c.rpm, c.torque, c.power / 1000.0,
                             c.bmep / 1e5, c.ve * 100.0, c.bsfc, c.knock_index);
                }
            }
        }
        "cycle" => {
            let rpm: f64 = flag(&args, "--rpm").and_then(|s| s.parse().ok()).unwrap_or(3000.0);
            let r = run_cycle(&design, rpm, 1.0, 1.0);
            println!("IMEP {:.2} bar · BMEP {:.2} bar · torque {:.1} Nm · p max {:.1} bar @ {:.0}° · knock {:.2}",
                     r.imep / 1e5, r.bmep / 1e5, r.torque, r.p_max / 1e5, r.theta_pmax, r.knock_index);
        }
        other => {
            eprintln!("unknown command: {other}");
            std::process::exit(2);
        }
    }
}
