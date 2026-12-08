package subjects

import "testing"

// F1-S1: stable names and canonical IDs for all nine subjects.
func TestSubjectNamesAndTitles(t *testing.T) {
	if len(All) != 9 {
		t.Fatalf("catalogue has %d subjects, want 9", len(All))
	}
	for _, subject := range []struct{ id, name, title string }{
		{"chinese", "语文", "古诗与写作"},
		{"math", "数学", "一次方程练习"},
		{"english", "英语", "初中 EnGLiSh 讲义"},
		{"physics", "物理", "磁铁实验"},
		{"chemistry", "化学", "酸碱实验"},
		{"biology", "生物", "植物光合作用"},
		{"politics", "政治", "道德与法治"},
		{"history", "历史", "历史复习提纲"},
		{"geography", "地理", "初中 GEOGRAPHY"},
	} {
		t.Run(subject.id, func(t *testing.T) {
			if got := Name(subject.id); got != subject.name {
				t.Errorf("Name(%q) = %q, want %q", subject.id, got, subject.name)
			}
			if got := Classify(subject.title); got != subject.id {
				t.Errorf("Classify(%q) = %q, want %q", subject.title, got, subject.id)
			}
		})
	}
	for _, id := range []string{"", " ", "Math", " math", "数学", "science", "morality", "other", "unknown"} {
		if got := Name(id); got != "" {
			t.Errorf("Name(%q) = %q, want an empty name", id, got)
		}
	}
}

func TestClassifyBoundariesAndLegacyTitles(t *testing.T) {
	for _, test := range []struct{ title, want string }{
		{"", "other"},
		{" \n\t", "other"},
		{"🧰 劳动教育", "other"},
		{"小学科学实验", "physics"},
		{"SCIENCE", "physics"},
		{"思想品德讲义", "politics"},
		{"Morality & ETHICS", "politics"},
		{"化学与科学实验", "chemistry"},
		{"地理与历史", "history"},
		{"数学与语文", "chinese"},
	} {
		if got := Classify(test.title); got != test.want {
			t.Errorf("Classify(%q) = %q, want %q", test.title, got, test.want)
		}
	}
}
