#![forbid(unsafe_code)]

mod kernel;

use std::io;

fn summarize(input: impl io::BufRead) -> Result<String, String> {
    kernel::summarize(input).map(|(count, sum, squares, min, max)| {
        format!("{count},{sum},{squares},{min},{max}")
    })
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
