/* Exact rational arithmetic for isolated research accounting. No broker or I/O. */
(function(root){
'use strict';
function gcd(a,b){a=a<0n?-a:a;while(b){const r=a%b;a=b;b=r;}return a||1n;}
function make(n,d=1n){if(d===0n)throw Error('Zero rational denominator');if(d<0n){n=-n;d=-d;}const g=gcd(n,d);return {n:n/g,d:d/g};}
function of(value){if(value&&typeof value.n==='bigint'&&typeof value.d==='bigint')return value;if(typeof value!=='number'||!Number.isFinite(value))throw Error('Finite research number required');const [mantissa,power='0']=String(value).toLowerCase().split('e'),parts=mantissa.split('.'),n=BigInt(parts.join('')),e=Number(power)-(parts[1]?.length||0);return e>=0?make(n*10n**BigInt(e)):make(n,10n**BigInt(-e));}
function add(a,b){a=of(a);b=of(b);return make(a.n*b.d+b.n*a.d,a.d*b.d);}
function neg(a){a=of(a);return {n:-a.n,d:a.d};}
function sub(a,b){return add(a,neg(b));}
function mul(a,b){a=of(a);b=of(b);return make(a.n*b.n,a.d*b.d);}
function div(a,b){a=of(a);b=of(b);return make(a.n*b.d,a.d*b.n);}
function compare(a,b){a=of(a);b=of(b);const delta=a.n*b.d-b.n*a.d;return delta<0n?-1:delta>0n?1:0;}
function floor(a){a=of(a);let q=a.n/a.d;if(a.n<0n&&a.n%a.d)q--;return {n:q,d:1n};}
function number(a){a=of(a);if(a.n===0n)return 0;const negative=a.n<0n,n=negative?-a.n:a.n,order=n.toString().length-a.d.toString().length,scale=35-order,q=scale>=0?(n*10n**BigInt(scale))/a.d:n/(a.d*10n**BigInt(-scale)),v=Number((negative?'-':'')+q.toString()+'e'+(-scale));if(!Number.isFinite(v))throw Error('Nonfinite rational transport');return v;}
const api={version:'research-rational/1',of,add,sub,mul,div,floor,compare,number};root.NathauxResearchRational=api;if(typeof module==='object'&&module.exports)module.exports=api;
})(typeof globalThis!=='undefined'?globalThis:this);
