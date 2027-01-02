//! Artist-selected strength for a sample and the rest of the alphabet.
//! Apply only to suggestions that passed all ordinary optical checks.
use super::{Check, Method, Options, Use};
use serde::{Deserialize, Serialize};

#[derive(Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub(super) struct Tuning {
    version: u8,
    sampled_percent: u8,
    unseen_percent: u8,
    #[serde(default)]
    skip_unseen_lower_to_upper: bool,
}

impl Tuning {
    pub fn load(options: &Options<'_>) -> Check<Option<Self>> {
        let Some(data) = options.tuning else {
            return Ok(None);
        };
        if options.inherit.is_some()
            || !matches!(options.method, Method::Optical | Method::Restrained)
        {
            return Err("use --tuning with optical or restrained fitting only".into());
        }
        let settings: Self = crate::parse(data, "optical tuning")?;
        if settings.version != 1 || settings.sampled_percent > 100 || settings.unseen_percent > 100
        {
            return Err("choose tuning version 1 and percentages from 0 to 100".into());
        }
        Ok(Some(settings))
    }

    pub fn strength(&self, item: &Use, a: char, b: char) -> u8 {
        if item.occurrences > 0 {
            self.sampled_percent
        } else if self.skip_unseen_lower_to_upper && a.is_lowercase() && b.is_uppercase() {
            0
        } else {
            self.unseen_percent
        }
    }
}
