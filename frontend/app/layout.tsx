import './style.css'; import type {ReactNode} from 'react';
export const metadata={title:'Study Desk | CourseTube',description:'Turn videos into learning paths'};
export default function Layout({children}:{children:ReactNode}){return <html lang="en"><body>{children}</body></html>}
