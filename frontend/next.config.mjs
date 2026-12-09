const backend = (process.env.BACKEND_URL || 'http://api:8000').replace(/\/$/, '');
export default {
 async rewrites() {
  return [{source:'/api/v1/:path*', destination: `${backend}/api/v1/:path*`}];
 }
};
