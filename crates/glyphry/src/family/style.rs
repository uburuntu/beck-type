//! The four OpenType style-linking slots use distinct, coordinated names,
//! flags and caret slopes. Slant is a property of the artist's drawing.
use serde::{Deserialize, Serialize};

/// One slot in a style-linked family. Italics require hand-drawn artwork.
#[derive(Clone, Copy, Debug, PartialEq, Eq, PartialOrd, Ord, Serialize, Deserialize)]
pub enum Style {
    Regular,
    Bold,
    Italic,
    BoldItalic,
}

/// Values for the name, OS/2, head, hhea and post tables of a grid font.
#[derive(Serialize)]
pub(crate) struct Metadata {
    pub label: &'static str,
    pub weight: u16,
    pub selection: u16,
    pub mac_style: u16,
    pub slope_run: i16,
    pub slope_rise: i16,
    pub angle: f64,
}

impl Style {
    pub fn italic(self) -> bool {
        matches!(self, Self::Italic | Self::BoldItalic)
    }
    pub fn bold(self) -> bool {
        matches!(self, Self::Bold | Self::BoldItalic)
    }
    pub fn label(self) -> &'static str {
        match self {
            Self::Regular => "Regular",
            Self::Bold => "Bold",
            Self::Italic => "Italic",
            Self::BoldItalic => "Bold Italic",
        }
    }
    pub(crate) fn metadata(self, slope: Option<[i16; 2]>) -> Result<Metadata, String> {
        let [run, rise] = match (self.italic(), slope) {
            (false, None) => [0, 1],
            (true, Some([run, rise])) if run != 0 && rise > 0 => [run, rise],
            (false, Some(_)) => return Err("slope only applies to an italic".into()),
            _ => {
                return Err(
                    "give an italic a slope of [horizontal run, positive rise], such as [1,3]"
                        .into(),
                );
            }
        };
        let bold = self.bold();
        let italic = self.italic();
        Ok(Metadata {
            label: self.label(),
            weight: if bold { 700 } else { 400 },
            // All grid fonts use typo metrics. REGULAR is mutually exclusive
            // with BOLD and ITALIC in fsSelection.
            selection: 128
                | u16::from(italic)
                | (u16::from(bold) << 5)
                | (u16::from(self == Self::Regular) << 6),
            mac_style: u16::from(bold) | (u16::from(italic) << 1),
            slope_run: run,
            slope_rise: rise,
            angle: -f64::from(run).atan2(f64::from(rise)).to_degrees(),
        })
    }
    pub(crate) fn stem(self, family: &str) -> String {
        format!(
            "{}-{}",
            family.replace(' ', ""),
            self.label().replace(' ', "")
        )
    }
}

impl std::str::FromStr for Style {
    type Err = String;
    fn from_str(text: &str) -> Result<Self, String> {
        Self::deserialize(serde::de::value::StrDeserializer::<serde::de::value::Error>::new(text))
            .map_err(|_| "expected Regular, Bold, Italic or BoldItalic".into())
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn flags_track_the_drawing_in_both_menus() {
        for (style, selection, mac) in [
            (Style::Regular, 192, 0),
            (Style::Bold, 160, 1),
            (Style::Italic, 129, 2),
            (Style::BoldItalic, 161, 3),
        ] {
            let info = style.metadata(style.italic().then_some([1, 3])).unwrap();
            assert_eq!((info.selection, info.mac_style), (selection, mac));
            assert_eq!(info.angle < 0., style.italic());
            assert!(style.metadata(Some([0, 0])).is_err());
        }
        assert_eq!(Style::BoldItalic.stem("Pine Post"), "PinePost-BoldItalic");
    }
}
