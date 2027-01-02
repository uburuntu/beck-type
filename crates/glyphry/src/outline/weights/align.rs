//! Reconcile harmless differences in the representation of a closed ring.
//! Work on staged drawings only. The endpoints stay fixed.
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

// Even identical command lists can pair the wrong corners of two
// polygons. Compare corresponding endpoints AND controls. Require a
// fourfold reduction in RMS point travel from the original start and
// a twofold margin over the runner-up. Leave weak evidence alone.
fn geometric_start(left: &Pen, right: &Pen) -> Option<usize> {
    if left == right || left.len() != right.len() || !(3..=256).contains(&left.len()) {
        return None;
    }
    let cost = |shift: usize| {
        let mut total = 0_u64;
        for (i, a) in left.iter().enumerate() {
            let b = &right[(i + shift) % right.len()];
            if a.len() != b.len() {
                return None;
            }
            for (x, y) in a.iter().zip(b) {
                for k in 0..2 {
                    total += u64::from(x[k].abs_diff(y[k])).pow(2);
                }
            }
        }
        Some(total)
    };
    let first = cost(0)?;
    if first == 0 {
        return None;
    }
    let mut best = (first, 0);
    let mut second = u64::MAX;
    for shift in 1..left.len() {
        let Some(travel) = cost(shift) else { continue };
        if travel < best.0 {
            second = best.0;
            best = (travel, shift);
        } else {
            second = second.min(travel);
        }
    }
    (best.1 != 0 && best.0 * 16 <= first && best.0 * 4 < second).then_some(best.1)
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
    geometric: bool,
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
            let mut alignment = reconcile(left, right);
            let mut point_travel = false;
            if geometric
                && alignment.is_none()
                && left.iter().map(Vec::len).eq(right.iter().map(Vec::len))
                && let (l, mut r) = (edges(left), edges(right))
                && let Some(shift) = geometric_start(&l, &r)
            {
                r.rotate_left(shift);
                alignment = Some((close(l), close(r), shift, [0, 0]));
                point_travel = true;
            }
            if let Some((l, r, offset, removed)) = alignment {
                *left = l;
                *right = r;
                a.paths[i] = outline(left);
                b.paths[i] = outline(right);
                let mut item = json!({"character":ch,"contour":i+1,
                    "second_start_offset":offset,"removed_collinear":removed});
                if point_travel {
                    item["reason"] = json!("point_travel");
                }
                decisions.push(item);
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
    fn check_corner_travel_even_when_every_command_is_a_line() {
        let ring = |points: &[[i16; 2]]| points.iter().map(|p| vec![*p]).collect::<Pen>();
        let a = ring(&[[0, 0], [100, 0], [100, 100], [0, 100]]);
        let b = ring(&[[108, 100], [-8, 100], [-8, 0], [108, 0]]);
        assert_eq!(geometric_start(&a, &b), Some(2));
        assert_eq!(geometric_start(&a, &a), None);
        // A rotated diamond is equidistant from two possible starts.
        let diamond = ring(&[[100, 50], [50, 100], [0, 50], [50, 0]]);
        assert_eq!(geometric_start(&a, &diamond), None);
        // A smaller movement at the cost of a much larger translation
        // does not justify changing an artist's point correspondence.
        let moved = ring(&[[200, 200], [100, 200], [100, 100], [200, 100]]);
        assert_eq!(geometric_start(&a, &moved), None);
        let mut mismatch = b;
        mismatch[1].insert(0, [0, 20]);
        assert_eq!(geometric_start(&a, &mismatch), None);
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
