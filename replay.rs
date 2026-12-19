// Offline simulation only. The fixture supplies both sides of the trust boundary.
include!("build/guard.rs");
use std::io::{self, BufRead};

fn parse<const N: usize>(words: impl Iterator<Item = String>) -> [u64; N] {
    words
        .map(|w| w.parse().expect("expected u64"))
        .collect::<Vec<_>>()
        .try_into()
        .unwrap_or_else(|_| panic!("expected {N} fields"))
}

fn main() {
    let [mut budget, mut calls, mut changes] = parse(std::env::args().skip(1));
    let mut last = 0;
    for line in io::stdin().lock().lines() {
        let line = line.expect("read failed");
        let body = line.split('#').next().unwrap().trim();
        if body.is_empty() {
            continue;
        }
        let [
            id,
            op,
            target,
            cost,
            rows,
            allowed,
            cap,
            ticket,
            kind,
            handle,
            price,
            count,
        ] = parse(body.split_whitespace().map(str::to_owned));
        let flag;
        (budget, calls, changes, last, flag) = step(
            budget, calls, changes, last, id, op, target, cost, rows, allowed, cap, ticket, kind,
            handle, price, count,
        );
        let decision = if flag == 1 { "allow" } else { "deny" };
        println!("{id} {decision} budget={budget} calls={calls} changes={changes} last={last}");
    }
}
