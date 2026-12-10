#![forbid(unsafe_code)]

use std::io::{self, BufRead, Read};

const MAX_ROWS: u64 = 5_000_000;
const MAX_LINE: usize = 32;
const MAX_VALUE: i64 = 1_000_000;

fn summarize(mut input: impl BufRead) -> Result<String, String> {
    let mut line = Vec::with_capacity(MAX_LINE + 1);
    let mut count = 0_u64;
    let mut sum = 0_i64;
    let mut squares = 0_i64;
    let mut min = MAX_VALUE;
    let mut max = -MAX_VALUE;

    loop {
        line.clear();
        let read = (&mut input)
            .take((MAX_LINE + 1) as u64)
            .read_until(b'\n', &mut line)
            .map_err(|_| "erro de leitura")?;
        if read == 0 {
            break;
        }
        if read > MAX_LINE {
            return Err("linha demasiado longa".into());
        }
        let row = line.strip_suffix(b"\n").unwrap_or(&line);
        let row = row.strip_suffix(b"\r").unwrap_or(row);
        let digits = row.strip_prefix(b"-").unwrap_or(row);
        let value = if !digits.is_empty() && digits.iter().all(u8::is_ascii_digit) {
            std::str::from_utf8(row).ok().and_then(|value| value.parse::<i64>().ok())
        } else {
            None
        };
        let value = value
            .filter(|value| (-MAX_VALUE..=MAX_VALUE).contains(value))
            .ok_or_else(|| format!("medição inválida na linha {}", count + 1))?;
        if count == MAX_ROWS {
            return Err("limite de medições excedido".into());
        }
        count += 1;
        sum += value;
        squares += value * value;
        min = min.min(value);
        max = max.max(value);
    }

    if count == 0 {
        return Err("ficheiro vazio".into());
    }
    Ok(format!("{count},{sum},{squares},{min},{max}"))
}

fn main() -> std::process::ExitCode {
    match summarize(io::stdin().lock()) {
        Ok(summary) => {
            println!("{summary}");
            std::process::ExitCode::SUCCESS
        }
        Err(error) => {
            eprintln!("{error}");
            std::process::ExitCode::from(2)
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn aggregates_exactly() {
        assert_eq!(summarize(&b"100\r\n-200\n50"[..]).unwrap(), "3,-50,52500,-200,100");
        assert_eq!(
            summarize(&b"-1000000\n1000000\n"[..]).unwrap(),
            "2,0,2000000000000,-1000000,1000000"
        );
    }

    #[test]
    fn rejects_invalid_data() {
        for input in ["", "\n", "+3\n", "1.5\n", " 2\n", "1000001\n", &"0".repeat(33)] {
            assert!(summarize(input.as_bytes()).is_err());
        }
    }
}
