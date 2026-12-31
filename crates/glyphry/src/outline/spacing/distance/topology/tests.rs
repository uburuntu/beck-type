use super::*;

fn path(d: &str) -> BezPath {
    BezPath::from_svg(d).unwrap()
}

fn check(a: &[BezPath], b: &[BezPath], placement: (f64, f64), overlaps: bool) {
    let shift = Vec2::from(placement);
    for (l, r, d) in [(a, b, shift), (b, a, -shift)] {
        match overlap(l, r, d) {
            Ink::Overlap(p) if overlaps => assert!(inside(l, p) && inside(r, p - d)),
            Ink::NoOverlap if !overlaps => (),
            other => panic!("expected overlap={overlaps} at {d:?}, got {other:?}"),
        }
    }
}

#[test]
fn crossing_touch_and_identical_shapes() {
    let bar = [path("M0 0H10V2H0Z")];
    let stem = [path("M0 0H2V10H0Z")];
    check(&bar, &stem, (4., -3.), true);
    check(&bar, &bar, (10., 2.), false);
    check(&bar, &bar, (5., 2.), false);
    check(&bar, &bar, (10., 0.), false);
    check(&bar, &bar, (9.999999, 0.), true);
    check(&bar, &bar, (0., 0.), true);
    assert_eq!(overlap(&bar, &bar, (10. - 1e-9, 0.).into()), Ink::Uncertain);
}

#[test]
fn hole_island_and_nonzero_winding() {
    let mut ring = [
        path("M0 0V100H100V0Z"),
        path("M10 10H90V90H10Z"),
        path("M40 40V60H60V40Z"),
    ];
    let dot = [path("M0 0V10H10V0Z")];
    check(&ring, &dot, (20., 45.), false);
    check(&ring, &dot, (30., 45.), false);
    check(&ring, &dot, (45., 45.), true);
    ring[1] = ring[1].reverse_subpaths();
    check(&ring, &dot, (20., 45.), true);
}

#[test]
fn non_dyadic_tangency_and_tiny_overlap() {
    // The x separation at height y=600t is 1800(t-1/3)^2.
    // Both crossings can be strictly between neighboring scanlines.
    let a = [path("M-100 0 Q200 300 -400 600 H-500 V0 Z")];
    let b = [path("M100 0 Q-200 300 400 600 H500 V0 Z")];
    check(&a, &b, (0., 0.), false);
    check(&a, &b, (1e-6, 0.), false);
    check(&a, &b, (-1e-6, 0.), true);
}

#[test]
fn shared_curve_with_different_segmentation() {
    let a = [path("M0 0 Q200 500 0 1000 H-100 V0 Z")];
    let b = [path("M0 0 Q100 250 100 500 Q100 750 0 1000 H300 V0 Z")];
    check(&a, &b, (0., 0.), false);
    check(&a, &b, (-1e-6, 0.), true);
    check(&a, &a, (0., 0.), true);
}
