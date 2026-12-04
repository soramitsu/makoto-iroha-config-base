//! Print only the visited source paths in the production ConfigReader's overlay order.
use iroha_config_base::read::ConfigReader;
use std::path::PathBuf;
fn main() {
    let path = PathBuf::from(std::env::args_os().nth(1).expect("config source path"));
    let Ok(reader) = ConfigReader::new()
        .without_env()
        .read_toml_with_extends(path)
    else {
        std::process::exit(2)
    };
    for source in reader.toml_sources() {
        let data = source.path().as_os_str().as_encoded_bytes();
        println!("{}", data.len());
        for byte in data {
            println!("{byte}");
        }
    }
    // Consume the unknown fields through the source API so the standalone graph oracle can
    // inspect files belonging to arbitrary configuration schemas.
    let mut reader = reader;
    for source in reader.toml_sources_mut() {
        source.table_mut().clear();
    }
    reader.into_result().expect("empty sources");
}
