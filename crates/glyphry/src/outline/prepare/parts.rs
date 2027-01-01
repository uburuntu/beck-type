//! Paint local instances in document order. A reference inherits the
//! style at the point of use. The target keeps its own transform, but
//! its former parents are outside the instance.
use super::{
    Affine, BTreeMap, BTreeSet, Check, Method, NS, PROFILE, SODIPODI, Scene, Style, inert, shapes,
};
use roxmltree::{Attribute, Node, NodeId};

const XLINK: &str = "http://www.w3.org/1999/xlink";
const NO_TARGET: &str = "use href=\"#name\" and give a drawing inside defs that id";

pub(super) fn placement(node: Node, a: Attribute) -> bool {
    node.has_tag_name((NS, "use"))
        && matches!(
            (a.namespace(), a.name()),
            (None, "href" | "x" | "y") | (Some(XLINK), "href")
        )
}

fn target<'a>(node: Node<'a, '_>) -> Check<&'a str> {
    let mut refs = node
        .attributes()
        .filter(|a| a.name() == "href" && placement(node, *a));
    let href = refs.next().ok_or(NO_TARGET)?.value();
    if refs.next().is_some() {
        return Err(NO_TARGET.into());
    }
    href.strip_prefix('#')
        .filter(|id| !id.is_empty())
        .ok_or_else(|| NO_TARGET.into())
}

fn check(matrix: Affine) -> Check<Affine> {
    if !matrix.is_finite()
        || matrix.determinant().abs() < 1e-7
        || matrix.as_coeffs().iter().any(|x| x.abs() > 16000.)
    {
        return Err("invalid or collapsed transform".into());
    }
    Ok(matrix)
}

pub(super) fn local_transform(node: Node) -> Check<Affine> {
    let Some(t) = node.attribute("transform") else {
        return Ok(Affine::IDENTITY);
    };
    let m = t
        .parse::<svgtypes::Transform>()
        .map_err(|_| "invalid transform")?;
    let matrix = Affine::new([m.a, m.b, m.c, m.d, m.e, m.f]);
    if !matrix.is_finite() {
        return Err("invalid transform".into());
    }
    Ok(matrix)
}

fn transform(node: Node, mut matrix: Affine) -> Check<Affine> {
    if node.has_attribute("transform") {
        matrix = check(matrix * local_transform(node)?)?;
    }
    if node.has_tag_name((NS, "use")) {
        matrix = check(
            matrix * Affine::translate((shapes::length(node, "x")?, shapes::length(node, "y")?)),
        )?;
    }
    Ok(matrix)
}

pub(super) struct Painter<'a, 'input, 'm> {
    mode: &'m Method,
    defs: BTreeMap<&'a str, Node<'a, 'input>>,
    active: Vec<NodeId>,
    steps: usize,
    pub(super) used: BTreeSet<String>,
}
impl<'a, 'input, 'm> Painter<'a, 'input, 'm> {
    pub(super) fn new(root: Node<'a, 'input>, mode: &'m Method) -> Check<Self> {
        let mut defs = BTreeMap::new();
        let mut ids = BTreeSet::new();
        if matches!(mode, Method::Unite(_)) {
            for node in root.descendants().filter(Node::is_element) {
                if let Some(id) = node.attribute("id")
                    && (id.is_empty() || id.chars().any(char::is_whitespace) || !ids.insert(id))
                {
                    return Err(format!("expected a unique SVG id, check {id:?}"));
                }
            }
            for library in root.children().filter(|n| n.has_tag_name((NS, "defs"))) {
                if library
                    .attributes()
                    .any(|a| a.namespace().is_some() || a.name() != "id")
                {
                    return Err(PROFILE.into());
                }
                for node in library.descendants().skip(1).filter(|n| !inert(*n)) {
                    let name = node.tag_name();
                    if name.namespace() != Some(NS)
                        || !(matches!(name.name(), "path" | "g" | "use")
                            || shapes::supported(name.name()))
                        || name.name() != "g" && !node.children().all(inert)
                    {
                        return Err(
                            "put only groups, local instances, paths and simple shapes in defs"
                                .into(),
                        );
                    }
                    Style::default().derive(node, true)?;
                    if name.name() == "use" {
                        target(node)?;
                    }
                    if let Some(id) = node.attribute("id") {
                        defs.insert(id, node);
                    }
                }
            }
        }
        Ok(Self {
            mode,
            defs,
            active: Vec::new(),
            steps: 0,
            used: BTreeSet::new(),
        })
    }

    pub(super) fn page(
        &mut self,
        scene: &mut Scene,
        root: Node<'a, 'input>,
        style: Style,
        matrix: Affine,
    ) -> Check<()> {
        // A previous panel may have failed partway through a nested reference.
        self.active.clear();
        self.steps = 0;
        self.used.clear();
        for node in root.children().filter(|n| !inert(*n)) {
            if (node.has_tag_name((NS, "title")) || node.has_tag_name((NS, "desc")))
                && node.children().all(|n| n.is_text())
                || node.has_tag_name((NS, "defs"))
                    && (matches!(self.mode, Method::Unite(_)) || node.children().all(inert))
                || node.has_tag_name((SODIPODI, "namedview")) && node.children().all(inert)
            {
                continue;
            }
            self.draw(scene, node, &style, matrix, 0)?;
        }
        Ok(())
    }

    fn draw(
        &mut self,
        scene: &mut Scene,
        node: Node<'a, 'input>,
        parent: &Style,
        outer: Affine,
        depth: usize,
    ) -> Check<()> {
        // Include empty groups and instances in the budget. The layer
        // limit alone does not bound a tree of repeated empty branches.
        self.steps += 1;
        if depth > 8 || self.steps > 1024 {
            return Err("too many nested groups or local instances on this SVG page".into());
        }
        let unite = matches!(self.mode, Method::Unite(_));
        if !unite && (shapes::supported(node.tag_name().name()) || node.has_tag_name((NS, "use"))) {
            return Err("use --unite for basic SVG shapes or local instances, or convert them to paths first".into());
        }
        let style = parent.derive(node, unite)?;
        let matrix = transform(node, outer)?;
        if node.has_tag_name((NS, "g")) {
            for child in node.children().filter(|n| !inert(*n)) {
                self.draw(scene, child, &style, matrix, depth + 1)?;
            }
        } else if node.has_tag_name((NS, "use")) {
            if !node.children().all(inert) {
                return Err("expected an empty use element".into());
            }
            let id = target(node)?;
            let &drawing = self
                .defs
                .get(id)
                .ok_or_else(|| format!("missing #{id}. {NO_TARGET}"))?;
            if self.active.contains(&drawing.id()) {
                return Err(format!("cyclic drawing reference to #{id}"));
            }
            self.used.insert(id.to_owned());
            self.active.push(drawing.id());
            self.draw(scene, drawing, &style, matrix, depth + 1)
                .map_err(|e| format!("#{id}: {e}"))?;
            self.active.pop();
        } else {
            scene.paint(node, style, matrix, self.mode)?;
            if let Some(&owner) = self.active.last()
                && let Some(def) = node.document().get_node(owner)
                && let Some(id) = def.attribute("id")
            {
                // Bound retained labels even when a large id is instantiated many times.
                let label = if id.len() <= 256 { id } else { "" };
                scene.layers.last_mut().unwrap().shared =
                    Some((label.to_owned(), node.range().start));
            }
        }
        Ok(())
    }
}
