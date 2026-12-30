const {test} = require('node:test');
const assert = require('node:assert/strict');
const {outline, transform, bounds} = require('../toolkit/workbench/geometry.js');

test('close lines and implied quadratic midpoints, including the seam and holes', () => {
  const points = [[0,0,true],[5,0,true],[5,4,false],[0,6,false],
                  [1,1,false],[3,2,true],[1,4,true]];
  assert.equal(outline({points,ends:[3,6]}), 'M0 0L5 0Q5 4 2.5 5Q0 6 0 0ZM1 4Q1 1 3 2L1 4Z');
  assert.equal(outline({points:[[1,1,false],[3,3,false],[5,1,false]],ends:[2]}),
    'M3 1Q1 1 2 2Q3 3 4 2Q5 1 3 1Z');
});

test('scale about the middle and baseline without crossing the cell', () => {
  const p = [[40,0],[400,700],[450,-200]];
  assert.deepEqual(bounds(transform(p,'width',600)),{left:0,bottom:-200,width:600,height:900});
  assert.deepEqual(transform(p,'height',450),[[40,0],[400,350],[450,-100]]);
  assert.deepEqual(transform(p,'left',200),[[190,0],[550,700],[600,-200]]);
  assert.deepEqual(transform(p,'width',410),p);
});
