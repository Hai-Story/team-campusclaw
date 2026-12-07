ALTER TABLE grade_assignments
 ADD INDEX idx_grade_assignment_subject(class_id,subject,id),
 ALGORITHM=INPLACE, LOCK=NONE;
