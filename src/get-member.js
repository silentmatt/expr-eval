export default function getMember(object, key) {
  var value = object[key];
  return typeof value === 'function' ? Function.prototype.bind.call(value, object) : value;
}
