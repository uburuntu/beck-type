use super::*;

fn path(d: &str) -> BezPath {
    BezPath::from_svg(d).unwrap()
}

fn gap(a: &[BezPath], b: &[BezPath], offset: (f64, f64), expected: f64) -> Gap {
    let gap = nearest(a, b, offset.into()).unwrap();
    let swapped = nearest(b, a, -Vec2::from(offset)).unwrap();
    for g in [gap, swapped] {
        assert!((g.distance - expected).abs() <= EPS, "{g:?} vs {expected}");
        assert_eq!(g.distance == 0., expected == 0.);
        assert!((g.distance - g.left.distance(g.right)).abs() <= EPS);
    }
    gap
}

#[test]
fn blank_and_separate_rows() {
    let boxy = [path("M0 0V10H10V0Z")];
    assert!(nearest(&boxy, &[], Vec2::ZERO).is_none());
    assert!(nearest(&[], &boxy, Vec2::ZERO).is_none());
    gap(&boxy, &boxy, (7., 15.), 5.);
    let g = gap(&boxy, &boxy, (13., -14.), 5.);
    assert_eq!(g.left, Point::new(10., 0.));
    assert_eq!(g.right, Point::new(13., -4.));
}

#[test]
fn overlapping_boxes_leave_a_diagonal_gap() {
    let low = [path("M0 0V10L10 0Z")];
    let high = [path("M0 10H10V0Z")];
    let g = gap(&low, &high, (2., 2.), 8_f64.sqrt());
    assert!((g.right - g.left - Vec2::new(2., 2.)).hypot() < EPS);
}

#[test]
fn crossing_edges_collinear_overlap_and_shared_endpoints() {
    let bar = [path("M0 0V2H10V0Z")];
    let stem = [path("M0 0V10H2V0Z")];
    // Both sets of vertices are outside the opposite bar.
    gap(&bar, &stem, (4., -3.), 0.);
    gap(&bar, &bar, (7., 2.), 0.);
    gap(&bar, &bar, (10., 2.), 0.);
    gap(&bar, &bar, (0., 0.), 0.);
}

#[test]
fn containment_checks_each_component_and_respects_holes() {
    let ring = [
        path("M0 0V40H40V0Z"),
        path("M5 5H35V35H5Z"),
        path("M16 16V24H24V16Z"),
    ];
    let dot = path("M0 0V2H2V0Z");
    let dots = [path("M80 0V2H82V0Z"), dot];
    gap(&ring, &dots, (10., 10.), 5.);
    gap(&ring, &dots, (2., 2.), 0.);
    gap(&ring, &dots, (17., 17.), 0.);
    gap(&ring, &dots, (14., 20.), 0.);
}

#[test]
fn tangent_and_separated_curves_at_non_dyadic_parameter() {
    // The extrema at t=1/3 fall between successive bisection points.
    let top = [path("M0 0Q30 90 60 -90Z")];
    let bottom = [path("M0 60Q30 -30 60 150Z")];
    let rule = [path("M0 30V40H60V30Z")];
    for second in [&bottom, &rule] {
        gap(&top, second, (0., 0.), 0.);
        gap(&top, second, (0., -1.), 0.);
        gap(&top, second, (0., 0.004), 0.004);
        let g = gap(&top, second, (0., 5.), 5.);
        assert!((g.left.x - 20.).abs() < 0.2);
        assert!((g.left.y - 30.).abs() < EPS);
    }
}

#[test]
fn a_corner_is_different_from_a_filled_intersection() {
    let square = [path("M0 0V100H100V0Z")];
    let hole = [path("M0 0V300H300V0Z"), path("M50 50H250V250H50Z")];
    for (a, b, position, relation) in [
        (&square[..], &square[..], (100., 0.), Relation::Touch),
        (&square, &square, (100., 100.), Relation::Touch),
        (&square, &square, (100.000001, 100.), Relation::Separate),
        (&square, &square, (99.999999, 0.), Relation::Overlap),
        (&square, &square, (0., 0.), Relation::Overlap),
        (&hole, &square, (100., 100.), Relation::Separate),
        (&hole, &square, (50., 100.), Relation::Touch),
        (&hole, &square, (49., 100.), Relation::Overlap),
    ] {
        let offset = Vec2::from(position);
        let (actual, g) = measure(a, b, offset).unwrap();
        assert_eq!(actual, relation, "{position:?}");
        assert_eq!(measure(b, a, -offset).unwrap().0, relation);
        if actual == Relation::Overlap {
            assert_eq!(g.left, g.right);
            assert!(a.iter().map(|p| p.winding(g.left)).sum::<i32>() != 0);
            assert!(b.iter().map(|p| p.winding(g.right - offset)).sum::<i32>() != 0);
        }
    }
}

#[test]
fn an_intersection_can_be_thinner_than_one_raster_pixel() {
    let a = [path("M0 0Q30 90 60 -90Z")];
    let b = [path("M0 60Q30 -30 60 150Z")];
    for (dy, r) in [
        (-0.000001, Relation::Overlap),
        (0., Relation::Touch),
        (0.000001, Relation::Separate),
    ] {
        let (actual, g) = measure(&a, &b, Vec2::new(0., dy)).unwrap();
        assert_eq!(actual, r, "{g:?}");
    }
}

#[test]
fn minimum_at_a_curve_extremum_close_to_a_whole_unit() {
    let arc = [path("M0 0Q30 90 60 -90Z")];
    let rule = [path("M0 80V90H60V80Z")];
    for dy in [-0.00001, 0., 0.00001] {
        let g = gap(&arc, &rule, (0., dy), 50. + dy);
        assert!((g.distance - 50. - dy).abs() <= TOUCH);
    }
    let q = quad(arc[0].segments().next().unwrap(), Vec2::ZERO);
    let mut g = Gap {
        distance: f64::INFINITY,
        left: Point::ZERO,
        right: Point::ZERO,
    };
    assert_eq!(search(q, q, &mut g, &mut 0, 60), None);
    assert_eq!(search(q, q, &mut g, &mut 100, 0), None);
}
