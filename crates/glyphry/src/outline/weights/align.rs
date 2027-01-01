//! Reconcile harmless differences in the representation of a closed ring.
//! Work on staged drawings only. A matching pair is always left alone.
//! Do not reverse, approximate, reorder contours or add interpolated points.
use super::{BTreeMap, Drawing, Value, json};
use crate::outline::geometry::{Pen, outline};

fn edges(pen: &Pen) -> Pen {
    let mut result = pen[1..].to_vec();
    if pen.last().unwrap().last() != pen[0].first() {
        result.push(pen[0].clone());
    }
    result
}

fn flat(a: [i16; 2], b: [i16; 2], c: [i16; 2]) -> bool {
    let vector = |p: [i16; 2], q: [i16; 2]| {
        (
            i64::from(q[0]) - i64::from(p[0]),
            i64::from(q[1]) - i64::from(p[1]),
        )
    };
    let (x, y) = vector(a, b);
    let (u, v) = vector(b, c);
    x * v == y * u && x * u + y * v > 0
}

// Keep the original starting point, even when it lies on a straight side.
fn simplify(ops: &mut Pen) {
    let mut previous = *ops.last().unwrap().last().unwrap();
    let mut out = Pen::new();
    for (i, op) in ops.iter().enumerate() {
        if let [middle] = op.as_slice()
            && let Some([end]) = ops.get(i + 1).map(Vec::as_slice)
            && flat(previous, *middle, *end)
        {
            continue;
        }
        previous = *op.last().unwrap();
        out.push(op.clone());
    }
    *ops = out;
}

fn close(mut ops: Pen) -> Pen {
    ops.insert(0, vec![*ops.last().unwrap().last().unwrap()]);
    ops
}

fn reconcile(a: &Pen, b: &Pen) -> Option<(Pen, Pen, usize, [usize; 2])> {
    if a.iter().map(Vec::len).eq(b.iter().map(Vec::len)) {
        return None;
    }
    let (mut left, mut right) = (edges(a), edges(b));
    let counts = [left.len(), right.len()];
    if counts[0] != counts[1] {
        simplify(&mut left);
        simplify(&mut right);
    }
    let n = left.len();
    if n != right.len() {
        return None;
    }
    let matches = |shift: usize| {
        left.iter()
            .enumerate()
            .all(|(i, op)| op.len() == right[(i + shift) % n].len())
    };
    let offset = if matches(0) {
        0
    } else {
        // Require a unique match. Repeated runs of the same operations
        // (e.g. an oval of four quadratics) do not identify a starting point.
        let mut candidates = (1..n).filter(|&shift| matches(shift));
        let only = candidates.next()?;
        if candidates.next().is_some() {
            return None;
        }
        only
    };
    right.rotate_left(offset);
    Some((close(left), close(right), offset, counts.map(|k| k - n)))
}

pub(super) fn drawings(
    first: &mut BTreeMap<char, Drawing>,
    second: &mut BTreeMap<char, Drawing>,
) -> Vec<Value> {
    let mut decisions = Vec::new();
    for (ch, a) in first {
        let Some(b) = second.get_mut(ch) else {
            continue;
        };
        if a.contours.len() != b.contours.len() {
            continue;
        }
        for (i, (left, right)) in a.contours.iter_mut().zip(&mut b.contours).enumerate() {
            if let Some((l, r, offset, removed)) = reconcile(left, right) {
                *left = l;
                *right = r;
                a.paths[i] = outline(left);
                b.paths[i] = outline(right);
                decisions.push(json!({"character":ch,"contour":i+1,
                    "second_start_offset":offset,"removed_collinear":removed}));
            }
        }
    }
    decisions
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn respect_controls_and_never_move_an_endpoint_off_the_original_line() {
        let a = vec![
            vec![[0, 0]],
            vec![[20, 0]],
            vec![[40, 0]],
            vec![[60, 20], [40, 40]],
            vec![[0, 40]],
        ];
        let b = vec![
            vec![[60, 0]],
            vec![[80, 20], [60, 40]],
            vec![[0, 40]],
            vec![[0, 0]],
        ];
        let (l, r, k, n) = reconcile(&a, &b).unwrap();
        assert_eq!(k, 3);
        assert_eq!(n, [1, 0]);
        assert_eq!(l[0], r[0]);
        assert_eq!(l[2], a[3]);
        assert_eq!(r[2], b[1]);
        let mut kink = a.clone();
        kink[1][0][1] = 1;
        assert!(reconcile(&kink, &b).is_none());
        assert!(reconcile(&a, &a).is_none());
        assert!(!flat([0, 0], [1, 0], [0, 0]));
    }
    #[test]
    fn refuse_a_guess_between_equal_command_patterns() {
        let a = vec![
            vec![[0, 0]],
            vec![[1, 0]],
            vec![[1, 1], [2, 2]],
            vec![[1, 2]],
            vec![[1, 1], [0, 0]],
        ];
        let mut b = edges(&a);
        b.rotate_left(1);
        assert!(reconcile(&a, &close(b)).is_none());
    }
}
