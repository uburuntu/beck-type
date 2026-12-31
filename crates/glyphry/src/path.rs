//! SVG path commands in local y-up font coordinates.
use std::fmt::Write;
use ttf_parser::OutlineBuilder;

#[derive(Default)]
pub(crate) struct Path(pub(crate) String);
impl OutlineBuilder for Path {
    fn move_to(&mut self, x: f32, y: f32) {
        write!(self.0, "M{x} {y}").unwrap()
    }
    fn line_to(&mut self, x: f32, y: f32) {
        write!(self.0, "L{x} {y}").unwrap()
    }
    fn quad_to(&mut self, x1: f32, y1: f32, x: f32, y: f32) {
        write!(self.0, "Q{x1} {y1} {x} {y}").unwrap()
    }
    fn curve_to(&mut self, x1: f32, y1: f32, x2: f32, y2: f32, x: f32, y: f32) {
        write!(self.0, "C{x1} {y1} {x2} {y2} {x} {y}").unwrap()
    }
    fn close(&mut self) {
        self.0.push('Z')
    }
}
