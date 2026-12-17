// Sum on-disk shards. This is not a VRAM estimate.
use std::{collections::HashSet, env, fs, path::PathBuf};
fn total(files: Vec<PathBuf>) -> Result<u64, String> {
    let mut seen = HashSet::new();
    let mut bytes = 0u64;
    if files.is_empty() {
        return Err("Usage: footprint model*.gguf".into());
    }
    for path in files {
        let real = fs::canonicalize(path).map_err(|e| e.to_string())?;
        if !real.is_file() || !seen.insert(real.clone()) {
            return Err(format!("Duplicate or invalid path {:?}", real));
        }
        let n = fs::metadata(real).map_err(|e| e.to_string())?.len();
        bytes = bytes.checked_add(n).ok_or("Size overflow")?;
    }
    Ok(bytes)
}
fn main() -> Result<(), String> {
    let bytes = total(env::args_os().skip(1).map(PathBuf::from).collect())?;
    println!(
        "{} bytes ({:.3} GiB on disk)",
        bytes,
        bytes as f64 / 1073741824.
    );
    Ok(())
}
#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn no_inputs() {
        assert!(total(vec![]).is_err())
    }
    #[test]
    fn duplicate() {
        let p = env::current_exe().unwrap();
        assert!(total(vec![p.clone(), p]).is_err())
    }
    #[test]
    fn byte_count() {
        let p = env::current_exe().unwrap();
        assert_eq!(
            total(vec![p.clone()]).unwrap(),
            fs::metadata(p).unwrap().len()
        )
    }
}
