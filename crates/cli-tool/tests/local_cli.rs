use std::process::Command;

fn cli() -> Command {
    Command::new(env!("CARGO_BIN_EXE_chimeractl"))
}

#[test]
fn plan_is_read_only_even_without_a_node_binary() {
    let dir = std::env::temp_dir().join(format!("chimera-plan-{}", std::process::id()));
    assert!(!dir.exists());
    let out = cli()
        .args([
            "up",
            "--plan",
            "--nodes",
            "2",
            "--mgmt-port",
            "8100",
            "--chimera-bin",
            "absent-test-binary",
            "--data-dir",
        ])
        .arg(&dir)
        .output()
        .unwrap();
    assert!(out.status.success());
    let nodes: serde_json::Value = serde_json::from_slice(&out.stdout).unwrap();
    assert_eq!(nodes[1]["mgmt"], 8101);
    assert_eq!(nodes[1]["name"], "fabric-1");
    assert!(!dir.exists());
}

#[test]
fn overflow_never_reaches_the_launcher() {
    let out = cli()
        .args(["up", "--nodes", "2", "--mgmt-port", "65535"])
        .output()
        .unwrap();
    assert!(!out.status.success());
    assert!(String::from_utf8_lossy(&out.stderr).contains("exceed 65535"));
}

#[test]
fn doctor_reports_failed_health_responses_in_json() {
    use std::io::{Read, Write};
    let socket = std::net::TcpListener::bind(("127.0.0.1", 0)).unwrap();
    let port = socket.local_addr().unwrap().port();
    let server = std::thread::spawn(move || {
        let (mut request, _) = socket.accept().unwrap();
        let mut buf = [0; 2048];
        request.read_exact(&mut buf[..4]).unwrap();
        assert_eq!(&buf[..4], b"GET ");
        let _ = request.read(&mut buf).unwrap();
        request
            .write_all(b"HTTP/1.1 503 Unavailable\r\nContent-Length: 0\r\n\r\n")
            .unwrap();
    });
    let out = cli()
        .args(["doctor", "--mgmt-port", &port.to_string(), "--json"])
        .output()
        .unwrap();
    assert!(!out.status.success());
    let rows: serde_json::Value = serde_json::from_slice(&out.stdout).unwrap();
    assert_eq!(rows[0]["ready"], false);
    assert!(rows[0]["detail"].as_str().unwrap().contains("503"));
    server.join().unwrap();
}
