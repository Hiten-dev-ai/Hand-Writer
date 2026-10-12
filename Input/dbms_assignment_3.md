# Database Management Systems
## Assignment - 3

1) Relational algebra applies operations to relations to produce new relations. Its fundamental operations are Selection, Projection, Union, Set Difference, Cartesian Product, and Rename. Derived operations are defined in terms of these basic operations for convenience and expressive power.

| Derived operation | Expression using basic operations |
| --- | --- |
| Set Intersection | R intersect S = R minus (R minus S) |
| Theta Join | R join-theta S = select-theta (R x S) |
| Natural Join | R natural-join S = project (select-equal (R x S)) |
| Division | R divide S = project-X(R) minus project-X((project-X(R) x S) minus R) |

```diagram
type: venn
left: Relation R
right: Relation S
overlap: R ∩ S
formula: R ∩ S = R - (R - S)
```

Intersection returns all tuples that appear in both compatible relations R and S. Theta join combines related tuples across two relations by first computing the full Cartesian product, then filtering rows that satisfy the given join predicate. Natural join equates common attributes between R and S, projecting out duplicate column instances. Division identifies tuples in R that match every tuple in relation S; the inner difference identifies absent pairings, and the outer difference eliminates any candidate failing full matching.

2) Consider an unnormalized university registration relation:

REGISTRATION(StudentID, StudentName, CourseID, CourseName, InstructorID, InstructorName, Grade)

The functional dependencies holding on this relation are:

StudentID -> StudentName
CourseID -> CourseName, InstructorID
InstructorID -> InstructorName
(StudentID, CourseID) -> Grade

The candidate key is the composite attribute pair (StudentID, CourseID), which uniquely identifies a student's final grade in a specific course.

In 1NF, every attribute contains strictly atomic values with no repeating multi-valued groups. However, the relation violates 2NF because of partial functional dependencies: StudentName depends solely on StudentID, while CourseName and InstructorID depend solely on CourseID rather than the full candidate key. We decompose to remove partial dependencies:

STUDENT(StudentID, StudentName)
COURSE_TEMP(CourseID, CourseName, InstructorID, InstructorName)
ENROLLMENT(StudentID, CourseID, Grade)

In 3NF, no non-prime attribute should be transitively dependent on a candidate key. In COURSE_TEMP, CourseID determines InstructorID, which in turn determines InstructorName. This introduces a transitive dependency CourseID -> InstructorName. Decomposing into 3NF yields:

STUDENT(StudentID, StudentName)
INSTRUCTOR(InstructorID, InstructorName)
COURSE(CourseID, CourseName, InstructorID)
ENROLLMENT(StudentID, CourseID, Grade)

[Registration] -> [Student, Course, Instructor] -> [Enrollment Links Keys]

3) Domain Relational Calculus uses variables that range over individual attribute domains rather than full tuples. Expressions follow the general form { <x1, x2, ..., xn> | P(x1, x2, ..., xn) }.

(i) Table: Employees(EmpID, Name, Salary)

a) Retrieve employees with a salary greater than 60000:
{ <e, n, s> | Employees(e, n, s) AND s > 60000 }

b) Retrieve the names of employees working in the HR department (assuming Department attribute):
{ <n> | exists e, s : Employees(e, n, s, 'HR') }

c) Retrieve employees whose salaries fall between 60000 and 90000:
{ <e, n, s> | Employees(e, n, s) AND s >= 60000 AND s <= 90000 }

(ii) Tables: Students(StudentID, Name, City) and Enrollments(EnrollmentID, StudentID, CourseID, Grade)

a) Retrieve names of students enrolled in CS101:
{ <n> | exists sid, city, eid, grade : Students(sid, n, city) AND Enrollments(eid, sid, 'CS101', grade) }

b) Retrieve names of all students who are from New York:
{ <n> | exists sid, city : Students(sid, n, city) AND city = 'New York' }

c) Find all students from Boston who are aged 23 (assuming Age attribute):
{ <n> | exists sid, city : Students(sid, n, city, 23) AND city = 'Boston' }

4) Scenario: A university database has:
Students: (StudentID, Name, Major)
Courses: (CourseID, CourseName)

To model student course registrations without loss or duplication, we recognize a many-to-many relationship between Students and Courses. A single relation storing combined student and course details would cause insertion, update, and deletion anomalies.

We design a normalized schema with a junction relation ENROLLMENT having composite primary key (StudentID, CourseID).

The functional dependencies are:
StudentID -> Name, Major
CourseID -> CourseName
(StudentID, CourseID) -> Enrollment facts

The decomposed 3NF schema tables are:
STUDENT(StudentID, Name, Major) [Key: StudentID]
COURSE(CourseID, CourseName) [Key: CourseID]
ENROLLMENT(StudentID, CourseID) [Key: (StudentID, CourseID)]

Every determinant is a candidate key. Partial and transitive dependencies are eliminated, ensuring 3NF compliance with zero redundancy.

[STUDENT] -> [ENROLLMENT] <- [COURSE]
