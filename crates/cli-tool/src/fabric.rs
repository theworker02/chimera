//! Readiness for the loopback nodes managed by chimeractl up.
use anyhow::{bail, ensure, Context, Result};
use serde::{Deserialize, Serialize};
use std::net::{Ipv4Addr, TcpListener, UdpSocket};
use std::process::Child;
use std::time::Duration;

#[derive(Debug, Clone, Serialize)]
pub struct Node {
    pub name: String,
    pub tcp: u16,
    pub quic: u16,
    pub mgmt: u16,
}

pub fn plan(count: u32, first: u16) -> Result<Vec<Node>> {
    ensure!((1..=128).contains(&count), "use 1 to 128 local nodes");
    ensure!(first > 0, "management port must be nonzero");
    let mut nodes = Vec::new();
    for i in 0..count as u16 {
        let mgmt = first
            .checked_add(i)
            .context("management ports exceed 65535")?;
        let tcp = 7400 + 2 * i;
        nodes.push(Node {
            name: format!("fabric-{i}"),
            tcp,
            quic: tcp + 1,
            mgmt,
        });
    }
    for n in &nodes {
        ensure!(
            !nodes.iter().any(|other| other.tcp == n.mgmt),
            "management port {} overlaps a mesh TCP port",
            n.mgmt
        );
    }
    Ok(nodes)
}

pub fn preflight(nodes: &[Node]) -> Result<()> {
    for n in nodes {
        for port in [n.tcp, n.mgmt] {
            TcpListener::bind((Ipv4Addr::LOCALHOST, port))
                .with_context(|| format!("{} TCP port {port} unavailable", n.name))?;
        }
        UdpSocket::bind((Ipv4Addr::LOCALHOST, n.quic))
            .with_context(|| format!("{} UDP port {} unavailable", n.name, n.quic))?;
    }
    Ok(())
}

#[derive(Deserialize)]
struct Health {
    status: String,
    node: String,
    wire: String,
}

#[derive(Serialize, Debug)]
pub struct Check {
    pub name: String,
    pub port: u16,
    pub ready: bool,
    pub detail: String,
}

async fn probe(client: &reqwest::Client, node: &Node) -> Result<String> {
    let url = format!("http://127.0.0.1:{}/health", node.mgmt);
    let mut response = client
        .get(url)
        .send()
        .await
        .context("health request failed")?;
    ensure!(response.status().is_success(), "HTTP {}", response.status());
    let mut bytes = Vec::new();
    while let Some(chunk) = response.chunk().await? {
        ensure!(
            bytes.len() + chunk.len() <= 16384,
            "oversized health response"
        );
        bytes.extend_from_slice(&chunk);
    }
    let health: Health = serde_json::from_slice(&bytes).context("invalid health JSON")?;
    ensure!(health.status == "ok", "node reported unhealthy");
    ensure!(health.node == node.name, "unexpected node name");
    let (major, minor) = health
        .wire
        .split_once('.')
        .context("invalid wire version")?;
    ensure!(
        major.parse::<u32>().is_ok() && minor.parse::<u32>().is_ok(),
        "invalid wire version"
    );
    Ok(health.wire)
}

pub async fn inspect(nodes: &[Node]) -> Result<Vec<Check>> {
    // The local health route is public. Never forward the CLI bearer or use an HTTP proxy.
    let client = reqwest::Client::builder()
        .no_proxy()
        .redirect(reqwest::redirect::Policy::none())
        .timeout(Duration::from_secs(2))
        .build()?;
    let mut pending = tokio::task::JoinSet::new();
    for n in nodes {
        let node = n.clone();
        let client = client.clone();
        pending.spawn(async move {
            let result = probe(&client, &node).await;
            Check {
                name: node.name,
                port: node.mgmt,
                ready: result.is_ok(),
                detail: result.unwrap_or_else(|err| err.to_string()),
            }
        });
    }
    let mut checks = Vec::new();
    while let Some(check) = pending.join_next().await {
        checks.push(check?);
    }
    checks.sort_by_key(|c| c.port);
    Ok(checks)
}

#[derive(Default)]
pub struct Children(pub Vec<Child>);

impl Drop for Children {
    fn drop(&mut self) {
        for child in &mut self.0 {
            if let Err(err) = child.kill() {
                if !matches!(child.try_wait(), Ok(Some(_))) {
                    eprintln!("could not stop child {}: {err}", child.id());
                    continue;
                }
            }
            if let Err(err) = child.wait() {
                eprintln!("could not reap child: {err}");
            }
        }
    }
}

pub async fn wait(nodes: &[Node], children: &mut Children) -> Result<()> {
    let start = tokio::time::Instant::now();
    loop {
        let checks = inspect(nodes).await?;
        for (node, child) in nodes.iter().zip(&mut children.0) {
            if let Some(status) = child.try_wait()? {
                bail!("{} exited during startup ({status})", node.name);
            }
        }
        let Some(failed) = checks.iter().find(|c| !c.ready) else {
            return Ok(());
        };
        if start.elapsed() >= Duration::from_secs(90) {
            bail!(
                "{} on {} did not become ready: {}",
                failed.name,
                failed.port,
                failed.detail
            );
        }
        tokio::time::sleep(Duration::from_millis(400)).await;
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use std::io::{Read, Write};

    #[test]
    fn validates_ranges_before_launch() {
        for (n, p) in [(0, 7600), (129, 7600), (2, 65535), (1, 0), (2, 7401)] {
            assert!(plan(n, p).is_err());
        }
        let nodes = plan(2, 65534).unwrap();
        assert_eq!(
            (nodes[1].tcp, nodes[1].quic, nodes[1].mgmt),
            (7402, 7403, 65535)
        );
    }

    fn fixture(name: &str, body: &'static str) -> Node {
        let listener = TcpListener::bind(("127.0.0.1", 0)).unwrap();
        let port = listener.local_addr().unwrap().port();
        std::thread::spawn(move || {
            let (mut stream, _) = listener.accept().unwrap();
            let mut req = [0; 2048];
            let len = stream.read(&mut req).unwrap();
            let text = String::from_utf8_lossy(&req[..len]).to_lowercase();
            assert!(text.starts_with("get /health "));
            assert!(!text.contains("authorization:"));
            write!(
                stream,
                "HTTP/1.1 200 OK\r\nContent-Length: {}\r\nConnection: close\r\n\r\n{}",
                body.len(),
                body
            )
            .unwrap();
        });
        Node {
            name: name.into(),
            tcp: 7400,
            quic: 7401,
            mgmt: port,
        }
    }

    #[tokio::test]
    async fn checks_every_endpoint_and_rejects_wrong_identity() {
        let body = r#"{"status":"ok","node":"fabric-0","wire":"1.2"}"#;
        let nodes = [
            fixture("fabric-0", body),
            fixture("fabric-1", body),
            fixture("fabric-2", "bad"),
        ];
        let checks = inspect(&nodes).await.unwrap();
        assert_eq!(checks.len(), 3);
        assert!(checks.windows(2).all(|pair| pair[0].port < pair[1].port));
        assert_eq!(checks.iter().filter(|c| c.ready).count(), 1);
        assert!(checks.iter().any(|c| c.name == "fabric-0" && c.ready));
        assert!(checks.iter().any(|c| c.detail == "unexpected node name"));
        assert!(checks.iter().any(|c| c.detail == "invalid health JSON"));
    }

    #[tokio::test]
    async fn refuses_unhealthy_or_missing_wire() {
        let a = fixture("a", r#"{"status":"down","node":"a","wire":"1.2"}"#);
        let b = fixture("b", r#"{"status":"ok","node":"b"}"#);
        assert!(inspect(&[a, b]).await.unwrap().iter().all(|c| !c.ready));
    }
}
